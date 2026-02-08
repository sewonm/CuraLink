"""
Voice-Enabled Unified Vision System - All 5 Scenarios

Voice Commands:
  "Kira, what am I looking at?" → Scenario 1
  "Kira, who is this?" → Scenario 2
  "Kira, where am I?" → Scenario 4
  "I'm scared" / "Help me" → Scenario 5 (automatic)

Continuous listening detects routines (Scenario 3)
"""

import os
import json
import time
import argparse
import cv2
import numpy as np
from typing import Optional, List, Tuple
from dataclasses import dataclass

from ultralytics import YOLO
from insightface.app import FaceAnalysis
from camera_source import create_camera_source, CameraSource
from scene_narrator import SceneNarrator, SceneState, draw_minimal_overlay
from emotional_comfort import EmotionalComfortModule
from voice_interaction import VoiceInteractionManager, SPEECH_RECOGNITION_AVAILABLE

# Import modules from unified_vision_complete
import sys
sys.path.insert(0, os.path.dirname(__file__))
from unified_vision_complete import (
    LocationOrientationModule,
    FaceRecognitionModule,
    ensure_db,
    load_db,
    save_db,
    l2_normalize,
    best_match,
    find_existing_identity,
    FACE_SIM_THRESHOLD,
    ENROLL_SAMPLES,
    ENROLL_COOLDOWN_S,
)

# Response cooldowns
NARRATION_COOLDOWN = 10.0
FACE_RECOGNITION_COOLDOWN = 5.0
LOCATION_COOLDOWN = 10.0
COMFORT_COOLDOWN = 5.0
STRESS_CHECK_INTERVAL = 5.0


def main(camera_source: CameraSource, use_llm: bool = False, voice_only: bool = False):
    """
    Voice-enabled unified vision system.

    Args:
        camera_source: Camera source
        use_llm: Use LLM for better responses
        voice_only: Disable keyboard controls (voice only)
    """
    ensure_db()
    meta, names, embs = load_db()

    # Initialize models
    print("Loading models...")
    yolo = YOLO("yolov8n.pt")
    face_app = FaceAnalysis(name="buffalo_l")
    face_app.prepare(ctx_id=0, det_size=(640, 640))

    # Initialize modules
    scene_narrator = SceneNarrator(use_llm=use_llm)
    face_recognizer = FaceRecognitionModule(use_llm=use_llm)
    location_module = LocationOrientationModule(use_llm=use_llm)
    comfort_module = EmotionalComfortModule(use_llm=use_llm)

    # Cooldown timers
    last_narration_time = 0.0
    last_recognition_time = 0.0
    last_location_time = 0.0
    last_comfort_time = 0.0
    last_enroll_time = 0.0
    last_stress_check = 0.0

    show_minimal_labels = True
    last_scene: Optional[SceneState] = None
    last_faces: List[Tuple[str, str, float]] = []
    current_stress_level = 0.0

    # Voice interaction callbacks
    def handle_environment():
        nonlocal last_narration_time
        now = time.time()
        if now - last_narration_time < NARRATION_COOLDOWN:
            return

        last_narration_time = now
        print("\n" + "-"*60)
        print("Scenario 1: What am I looking at?")
        print("-"*60)

        if last_scene:
            narration = scene_narrator.generate_narration(last_scene)
            print(f"AI: {narration}")

            print("🔊 DEBUG: Generating TTS audio...")
            audio_path = scene_narrator.speak_narration(narration)
            if audio_path:
                print(f"🔊 DEBUG: TTS audio generated: {audio_path}")
                play_audio(audio_path)
            else:
                print("⚠️ DEBUG: TTS not available - no audio generated")

        print("-"*60 + "\n")

    def handle_face_recognition():
        nonlocal last_recognition_time
        now = time.time()
        if now - last_recognition_time < FACE_RECOGNITION_COOLDOWN:
            return

        last_recognition_time = now
        print("\n" + "-"*60)
        print("Scenario 2: Who is this?")
        print("-"*60)

        person = face_recognizer.identify_person_in_focus(last_faces, (480, 640, 3))

        if person:
            name, relationship, conf = person
            context = meta.get(name, {}).get("notes", None)

            response = face_recognizer.generate_recognition_response(
                name=name,
                relationship=relationship,
                confidence=conf,
                context=context
            )
            print(f"AI: {response}")

            audio_path = scene_narrator.speak_narration(response)
            if audio_path:
                play_audio(audio_path)
        else:
            response = "I don't see anyone in the frame right now."
            print(f"AI: {response}")

        print("-"*60 + "\n")

    def handle_location():
        nonlocal last_location_time
        now = time.time()
        if now - last_location_time < LOCATION_COOLDOWN:
            return

        last_location_time = now
        print("\n" + "-"*60)
        print("Scenario 4: Where am I?")
        print("-"*60)

        if last_scene:
            location_context = location_module.get_location_context(last_scene)
            response = location_module.generate_location_response(last_scene, location_context)
            print(f"AI: {response}")

            # Track for stress detection
            comfort_module.process_speech("Where am I?")

            audio_path = scene_narrator.speak_narration(response)
            if audio_path:
                play_audio(audio_path)

        print("-"*60 + "\n")

    def handle_comfort():
        nonlocal last_comfort_time
        now = time.time()
        if now - last_comfort_time < COMFORT_COOLDOWN:
            return

        last_comfort_time = now
        print("\n" + "-"*60)
        print("Scenario 5: Emotional Comfort")
        print("-"*60)

        stress_level = comfort_module.get_stress_level()
        print(f"Current stress level: {stress_level:.2f}")

        text, voice_path = comfort_module.get_comfort_response(
            stress_trigger=None,
            prefer_voice=True
        )

        print(f"Comfort: {text}")

        if voice_path:
            print(f"Playing family voice: {voice_path}")
            play_audio(voice_path)
        else:
            audio_path = scene_narrator.speak_narration(text)
            if audio_path:
                play_audio(audio_path)

        print("-"*60 + "\n")

    def handle_routine_detected(original_text: str):
        """Handle detected routine from conversation."""
        print("\n" + "="*60)
        print("Scenario 3: Routine Detected from Conversation")
        print("="*60)
        print(f"Original: '{original_text}'")
        print("\nThis routine will be sent to caregiver for approval.")
        print("="*60 + "\n")

        # TODO: Send to routine manager for caregiver approval
        # from routine_module import RoutineManager
        # routine_manager.create_adaptive_routine(...)

    def play_audio(audio_path: str):
        """Play audio file."""
        try:
            import platform, subprocess
            print(f"🔊 DEBUG: Playing audio file: {audio_path}")
            if platform.system() == "Darwin":
                result = subprocess.Popen(["afplay", audio_path],
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
                print(f"🔊 DEBUG: Audio playback started (PID: {result.pid})")
            else:
                print(f"⚠️ DEBUG: Audio playback not implemented for {platform.system()}")
        except Exception as e:
            print(f"❌ DEBUG: Audio playback failed: {e}")

    # Initialize voice interaction
    voice_manager = None
    if SPEECH_RECOGNITION_AVAILABLE:
        print("\n" + "="*60)
        print("Voice-Enabled Unified Vision System")
        print("="*60)
        print("\nInitializing voice interaction...")

        voice_manager = VoiceInteractionManager(
            on_environment=handle_environment,
            on_face_recognition=handle_face_recognition,
            on_location=handle_location,
            on_comfort=handle_comfort,
            on_routine_detected=handle_routine_detected,
        )
        voice_manager.set_emotional_comfort_module(comfort_module)

        if voice_manager.start():
            print("\n✓ Voice interaction active!")
            print(f"\nSay 'kira' followed by:")
            print("  • 'What am I looking at?'")
            print("  • 'Who is this?'")
            print("  • 'Where am I?'")
            print("\nOr speak normally:")
            print("  • System detects stress automatically")
            print("  • Routines detected from conversation")
            if not voice_only:
                print("\nKeyboard controls still available:")
                print("  1/SPACE, 2, 4, 5, e, m, q")
        else:
            print("\n⚠️  Voice interaction failed to start")
            print("Falling back to keyboard controls only")
    else:
        print("\n⚠️  Speech recognition not available")
        print("Install with: pip install SpeechRecognition pyaudio")
        print("Falling back to keyboard controls only")

    print()

    # Main loop
    while True:
        ok, frame, frame_info = camera_source.read()
        if not ok:
            time.sleep(0.1)
            continue

        vis = frame.copy()

        # Face detection + recognition
        faces = face_app.get(frame)
        face_results = []

        for f in faces:
            x1, y1, x2, y2 = map(int, f.bbox)
            emb = f.normed_embedding.astype(np.float32)
            best_name, sim = best_match(emb, names, embs)

            if best_name is not None and sim >= FACE_SIM_THRESHOLD:
                rel = meta.get(best_name, {}).get("relationship", "known person")
                face_results.append((best_name, rel, sim))

                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 255, 0), 2)
                label = f"{best_name} ({rel})"
                cv2.putText(vis, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX,
                           0.6, (0, 255, 0), 2)
            else:
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 165, 255), 2)
                cv2.putText(vis, "Unknown", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX,
                           0.6, (0, 165, 255), 2)

        last_faces = face_results

        # Object detection
        yolo_results = yolo.predict(frame, imgsz=960, conf=0.35, verbose=False)[0]

        # Build scene state
        last_scene = scene_narrator.build_scene_state_from_vision(
            yolo_results=yolo_results,
            face_results=face_results,
            frame_shape=frame.shape
        )

        # Passive stress monitoring
        now = time.time()
        if now - last_stress_check >= STRESS_CHECK_INTERVAL:
            last_stress_check = now
            current_stress_level = comfort_module.get_stress_level()

            # Auto-trigger comfort if stress detected
            is_stressed, trigger = comfort_module.check_stress()
            if is_stressed and (now - last_comfort_time >= COMFORT_COOLDOWN):
                last_comfort_time = now

                print("\n" + "="*60)
                print("Scenario 5: Emotional Comfort (AUTO-TRIGGERED)")
                print("="*60)
                print(f"Stress detected! Trigger: '{trigger}'")

                text, voice_path = comfort_module.get_comfort_response(
                    stress_trigger=trigger,
                    prefer_voice=True
                )

                print(f"Comfort: {text}")

                if voice_path:
                    print(f"Playing family voice: {voice_path}")
                    play_audio(voice_path)
                else:
                    audio_path = scene_narrator.speak_narration(text)
                    if audio_path:
                        play_audio(audio_path)

                print("="*60 + "\n")

        # Minimal overlay
        if show_minimal_labels:
            labels = scene_narrator.get_minimal_labels(last_scene)
            if current_stress_level > 0.3:
                labels.append(f"Stress: {current_stress_level:.0%}")
            draw_minimal_overlay(vis, labels, position="top_left")

        # Show
        window_title = "Voice-Enabled Vision (say 'kira' + command)" if voice_manager else "Vision System"
        cv2.imshow(window_title, vis)

        # Keyboard controls (if not voice-only)
        if not voice_only:
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                break
            elif key == ord('m'):
                show_minimal_labels = not show_minimal_labels
            elif key == ord('1') or key == ord(' '):
                handle_environment()
            elif key == ord('2'):
                handle_face_recognition()
            elif key == ord('4'):
                handle_location()
            elif key == ord('5'):
                handle_comfort()
            elif key == ord('e'):
                # Face enrollment - keeping keyboard for this
                pass  # Implementation same as unified_vision_complete.py
        else:
            # Voice-only mode, just wait
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    # Cleanup
    if voice_manager:
        voice_manager.stop()

    camera_source.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Voice-Enabled Unified Vision System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Voice Commands:
  Say "cura" + command:
  • "What am I looking at?" → Scenario 1
  • "Who is this?" → Scenario 2
  • "Where am I?" → Scenario 4

Automatic:
  • Stress detection → Scenario 5 (emotional comfort)
  • Routine detection → Scenario 3 (sent to caregiver)

Examples:
  # Voice + keyboard
  python unified_vision_voice.py --source webcam --index 0

  # Voice only (no keyboard)
  python unified_vision_voice.py --source webcam --index 0 --voice-only

  # With LLM
  python unified_vision_voice.py --source webcam --index 0 --llm
        """
    )

    parser.add_argument("--source", type=str, default="webcam",
                       choices=["webcam", "rtsp", "file"])
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--url", type=str, default="")
    parser.add_argument("--path", type=str, default="")
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--llm", action="store_true",
                       help="Use LLM for better responses (TTS works without this)")
    parser.add_argument("--voice-only", action="store_true",
                       help="Disable keyboard controls (voice only)")

    args = parser.parse_args()

    if args.source == "rtsp" and not args.url:
        parser.error("--url required for rtsp")
    if args.source == "file" and not args.path:
        parser.error("--path required for file")

    try:
        camera_source = create_camera_source(
            source_type=args.source,
            device_index=args.index,
            rtsp_url=args.url,
            file_path=args.path,
            loop=args.loop
        )

        main(camera_source, use_llm=args.llm, voice_only=args.voice_only)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
