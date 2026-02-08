"""
Unified Vision System with Conversational AI

Uses OpenAI for natural conversation while integrating all 5 scenarios:
1. Environment description ("What am I looking at?")
2. Face recognition ("Who is this?")
3. Routine detection (background monitoring)
4. Location orientation ("Where am I?")
5. Emotional comfort ("I'm scared/confused")

Usage:
    python unified_vision_conversational.py --source webcam --index 0

Requirements:
    - OPENAI_API_KEY environment variable must be set
    - All dependencies from requirements.txt
"""

import os
import cv2
import numpy as np
import time
import uuid
import argparse
from pathlib import Path

from camera_source import CameraSource, create_camera_source
from scene_narrator import SceneNarrator
from emotional_comfort import EmotionalComfortModule
from conversational_orchestrator import ConversationalOrchestrator, OPENAI_AVAILABLE
from voice_interaction import VoiceListener, SPEECH_RECOGNITION_AVAILABLE
from routine_module import RoutineManager
from auto_face_enrollment import AutoFaceEnrollment
from location_navigator import LocationNavigator, get_navigator

import sys
sys.path.insert(0, os.path.dirname(__file__))
from unified_vision_complete import (
    LocationOrientationModule,
    FaceRecognitionModule,
)

from ultralytics import YOLO
from insightface.app import FaceAnalysis
import json

# Constants
FACE_SIM_THRESHOLD = 0.40
FACE_DB_DIR = Path("face_db")
FACE_DB_META = FACE_DB_DIR / "meta.json"


def main(camera_source: CameraSource):
    """Main loop with conversational AI."""

    # Check requirements
    if not OPENAI_AVAILABLE:
        print("❌ OpenAI library not available. Install with: pip install openai")
        print("❌ Also set OPENAI_API_KEY environment variable")
        return

    if not SPEECH_RECOGNITION_AVAILABLE:
        print("❌ Speech recognition not available. Install with:")
        print("   pip install SpeechRecognition pyaudio")
        return

    # Load models
    print("Loading models...")
    yolo = YOLO("yolov8n.pt")
    face_app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    face_app.prepare(ctx_id=0, det_size=(640, 640))

    # Initialize modules (all without LLM, using OpenAI instead)
    scene_narrator = SceneNarrator(use_llm=False)
    face_recognizer = FaceRecognitionModule(use_llm=False)
    location_module = LocationOrientationModule(use_llm=False)
    comfort_module = EmotionalComfortModule(use_llm=False)
    routine_manager = RoutineManager()

    # Audio helper
    def play_audio(audio_path: str):
        """Play audio file."""
        try:
            import platform, subprocess
            print(f"🔊 DEBUG: Playing audio file: {audio_path}")
            if platform.system() == "Darwin":
                result = subprocess.Popen(
                    ["afplay", audio_path],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                print(f"🔊 DEBUG: Audio playback started (PID: {result.pid})")
        except Exception as e:
            print(f"❌ DEBUG: Audio playback failed: {e}")

    # Initialize auto face enrollment
    def speak_prompt(text: str):
        """Speak TTS prompt for face enrollment."""
        audio_path = scene_narrator.speak_narration(text)
        if audio_path:
            play_audio(audio_path)

    auto_enrollment = AutoFaceEnrollment(
        face_db_dir=FACE_DB_DIR,
        tts_callback=speak_prompt
    )

    # Initialize location navigator
    navigator = get_navigator()

    print("✓ Modules initialized (with auto face enrollment + navigation)")

    # Load face database
    def load_face_db():
        if FACE_DB_META.exists():
            with open(FACE_DB_META) as f:
                return json.load(f)
        return {}

    meta = load_face_db()
    embs_path = FACE_DB_DIR / "embeddings.npz"

    # Load embeddings file if it exists
    if embs_path.exists():
        data = np.load(embs_path, allow_pickle=True)
        names = list(data["names"])
        embs = data["embs"]
    else:
        names = []
        embs = np.array([])

    def best_match(query_emb, names, embs):
        if len(names) == 0 or len(embs) == 0:
            return None, 0.0
        sims = np.dot(embs, query_emb)
        idx = int(np.argmax(sims))
        return names[idx], float(sims[idx])

    # State
    last_scene = None
    last_faces = []
    show_minimal_labels = True

    # ----------------------------
    # Scenario handler functions
    # ----------------------------
    def handle_describe_environment() -> str:
        """Scenario 1: Describe the environment."""
        if last_scene:
            narration = scene_narrator.generate_narration(last_scene)
            return narration
        return "I can't see anything right now."

    def handle_identify_person() -> str:
        """Scenario 2: Identify person in view."""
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
            return response
        return "I don't see anyone in the frame right now."

    def handle_get_location() -> str:
        """Scenario 4: Get location information with navigation offer."""
        # Try to get current location from IP if not set
        if not navigator.current_location:
            loc = navigator.get_current_location_from_ip()
            if loc:
                navigator.update_current_location(loc.latitude, loc.longitude)

        # Get visual location context
        visual_context = ""
        if last_scene:
            location_context = location_module.get_location_context(last_scene)
            visual_context = location_module.generate_location_response(last_scene, location_context)

        # Add GPS location info if available
        location_info = []
        if navigator.current_location:
            location_info.append("I can see your GPS location.")

            if navigator.home_location:
                distance = navigator.get_distance_to_home()
                if distance:
                    if distance < 50:
                        location_info.append("You're at home right now.")
                    elif distance < 1000:
                        location_info.append(f"You're about {int(distance)} meters from home.")
                    else:
                        location_info.append(f"You're about {distance/1000:.1f} kilometers from home.")

                    # Offer navigation if far from home
                    if distance > 100:
                        location_info.append("Would you like me to guide you home? Just say 'take me home'.")
            else:
                location_info.append("Your home location isn't set yet, so I can't tell you how far you are from home.")

        # Track for stress detection
        comfort_module.process_speech("Where am I?")

        # Combine visual and GPS info
        if visual_context and location_info:
            return f"{visual_context} {' '.join(location_info)}"
        elif visual_context:
            return visual_context
        elif location_info:
            return " ".join(location_info)
        else:
            return "I'm not sure exactly where we are right now, but I'm here with you."

    def handle_provide_comfort() -> str:
        """Scenario 5: Provide emotional comfort."""
        text, voice_path = comfort_module.get_comfort_response(
            stress_trigger=None,
            prefer_voice=True
        )
        if voice_path:
            # Play the family voice message without AI talking over it
            play_audio(voice_path)
            # Return special marker to tell LLM not to speak
            return "[VOICE_MESSAGE_PLAYED] A comforting voice message from your family has been played. No additional response needed."
        return text

    # ----------------------------
    # Navigation handlers
    # ----------------------------
    def handle_start_navigation_home() -> str:
        """Start navigation to home."""
        if not navigator.home_location:
            return "I'm sorry, but your home location hasn't been set yet. Please ask your caregiver to set your home address in the dashboard."

        if not navigator.current_location:
            # Try to get location from IP as fallback
            loc = navigator.get_current_location_from_ip()
            if loc:
                navigator.update_current_location(loc.latitude, loc.longitude)
            else:
                return "I'm having trouble getting your current location. Please make sure location services are enabled."

        # Build current location description
        current_location_desc = ""
        try:
            # Try to reverse geocode current location to get address
            result = navigator.ors.pelias_reverse(
                point=[navigator.current_location.longitude, navigator.current_location.latitude],
                size=1
            )
            if result and 'features' in result and len(result['features']) > 0:
                current_address = result['features'][0]['properties'].get('label', None)
                if current_address:
                    current_location_desc = f"You are currently at {current_address}. "
        except:
            # If reverse geocoding fails, just mention general coordinates
            current_location_desc = f"You are currently at coordinates {navigator.current_location.latitude:.4f}, {navigator.current_location.longitude:.4f}. "

        # Start navigation
        success = navigator.start_navigation_home()
        if success:
            # Get first instruction
            step = navigator.get_current_instruction()
            if step:
                instruction = step.to_speech()
                distance = navigator.get_distance_to_home()
                distance_text = f"{int(distance)} meters" if distance < 1000 else f"{distance/1000:.1f} kilometers"
                return f"{current_location_desc}Okay, I'll guide you home. You're about {distance_text} away. {instruction}"
            return f"{current_location_desc}Navigation started. Getting directions..."
        else:
            return "I'm sorry, I couldn't start navigation. Please try again or ask for help."

    def handle_get_navigation_status() -> str:
        """Get current navigation status and next instruction."""
        if not navigator.navigation_active:
            return "Navigation is not active. Say 'take me home' to start navigation."

        progress = navigator.check_navigation_progress()

        if progress["status"] == "arrived":
            return "You've arrived home! Welcome back."

        if progress["status"] == "continuing" or progress["status"] == "navigating":
            return progress["instruction"]

        if progress["status"] == "final_approach":
            return progress["instruction"]

        return "Continue following the path. I'm checking your progress..."

    def handle_stop_navigation() -> str:
        """Stop navigation."""
        if navigator.navigation_active:
            navigator.stop_navigation()
            return "Navigation stopped. Let me know if you need help getting home."
        return "Navigation is not active."

    # ----------------------------
    # NEW: Enrollment callbacks for orchestrator
    # ----------------------------
    def on_get_enrollment_status() -> str:
        """
        Returns a simple status string the LLM can use to decide:
        - whether an unknown person is visible/pending
        - which fields are missing (name/relationship/context)
        """
        snapshot = auto_enrollment.get_last_identity_snapshot()
        unknown_count = auto_enrollment.get_active_unknown_count()
        pending = auto_enrollment.pending_enrollment is not None

        missing = []
        if not snapshot.get("name"):
            missing.append("name")
        if not snapshot.get("relationship"):
            missing.append("relationship")
        if not snapshot.get("context_bullets") and not snapshot.get("context"):
            missing.append("context")

        return (
            f"unknown_visible={unknown_count > 0}; "
            f"pending={pending}; "
            f"missing={','.join(missing) or 'none'}; "
            f"last_name={snapshot.get('name')}"
        )

    def on_enroll_person(name: str, relationship: str, context: str) -> str:
        """
        Called by the LLM tool/function (enroll_person).
        Saves embedding + meta with notes/context, then reloads DB in this process.
        """
        nonlocal meta, names, embs

        ok = auto_enrollment.enroll_from_conversation(
            name=name,
            relationship=relationship,
            context=context,
            context_bullets=None
        )

        if ok:
            # Reload face DB + embeddings so recognition works immediately
            meta = load_face_db()
            ep = FACE_DB_DIR / "embeddings.npz"
            if ep.exists():
                data = np.load(ep, allow_pickle=True)
                names = list(data["names"])
                embs = data["embs"]
            return "enrolled=true"
        return "enrolled=false"

    # ----------------------------
    # Initialize conversational orchestrator
    # ----------------------------
    print("\n" + "=" * 60)
    print("Kira - Conversational AI Assistant")
    print("=" * 60)
    print("\nInitializing OpenAI conversational orchestrator...")

    try:
        orchestrator = ConversationalOrchestrator(
            on_describe_environment=handle_describe_environment,
            on_identify_person=handle_identify_person,
            on_get_location=handle_get_location,
            on_provide_comfort=handle_provide_comfort,

            # Navigation
            on_start_navigation_home=handle_start_navigation_home,
            on_get_navigation_status=handle_get_navigation_status,
            on_stop_navigation=handle_stop_navigation,

            # Face enrollment
            on_get_enrollment_status=on_get_enrollment_status,
            on_enroll_person=on_enroll_person,
        )
        print("✓ Conversational AI ready!")
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
        return

    # ----------------------------
    # Voice interaction callback
    # ----------------------------
    last_response_time = 0
    RESPONSE_COOLDOWN = 2.0  # Don't respond more than once per 2 seconds

    def on_wake_word_command(user_text: str):
        """
        Handle user voice input through conversational AI.

        IMPORTANT:
        - Always feed speech into auto_enrollment buffer so it can build relationship/context
        - Do NOT auto-enroll immediately here (LLM should ask follow-ups then call enroll_person)
        """
        nonlocal last_response_time

        now = time.time()
        if now - last_response_time < RESPONSE_COOLDOWN:
            return
        last_response_time = now

        # Track speech for stress detection
        comfort_module.process_speech(user_text)

        # ✅ Feed enrollment module every utterance (captures name/relationship/context over time)
        auto_enrollment.process_speech(user_text)

        # Process through conversational AI (LLM may call enroll_person if appropriate)
        response = orchestrator.process_user_input(user_text)

        # Check if a family voice message was already played (skip TTS to avoid overlap)
        if "[VOICE_MESSAGE_PLAYED]" in response:
            print("🔊 DEBUG: Family voice message already played, skipping TTS to avoid overlap")
            return

        # Speak response via TTS
        print("🔊 DEBUG: Generating TTS for response...")
        audio_path = scene_narrator.speak_narration(response)
        if audio_path:
            print(f"🔊 DEBUG: TTS generated: {audio_path}")
            play_audio(audio_path)
        else:
            print("⚠️ DEBUG: TTS not available")

    # Threaded VoiceListener from voice_interaction.py
    print("\nInitializing voice interaction...")

    from voice_interaction import VoiceCommand

    def on_voice_command(command: VoiceCommand):
        """Called when wake word + command is detected by VoiceListener."""
        if command.text:
            on_wake_word_command(command.text)

    def on_routine_detected(routine_text: str, original: str):
        """Called when routine is detected in background listening."""
        print(f"\n📋 Routine detected from conversation!")
        print(f"   Original: '{original}'")
        print(f"   Extracted: '{routine_text}'")

        # Parse routine details
        task = routine_text
        frequency = "daily"   # Default
        time_of_day = "morning"  # Default
        is_simple_task = False

        rt = routine_text.lower()

        # Try to detect time of day
        if "morning" in rt:
            time_of_day = "morning"
        elif "afternoon" in rt:
            time_of_day = "afternoon"
        elif "evening" in rt or "night" in rt:
            time_of_day = "evening"

        # Try to detect frequency
        if "every day" in rt or "daily" in rt:
            frequency = "daily"
        elif "every week" in rt or "weekly" in rt:
            frequency = "weekly"
        elif "today" in rt or "tonight" in rt or "later" in rt:
            frequency = "once"
            is_simple_task = True

        # Detect simple/low-risk tasks that can be auto-approved
        simple_task_keywords = [
            "drink water", "have water", "get water",
            "take a break", "rest", "relax",
            "stretch", "stand up",
            "check", "look at", "remind me"
        ]
        if any(k in rt for k in simple_task_keywords):
            is_simple_task = True

        try:
            if is_simple_task:
                # Auto-approve simple tasks directly to active
                routine_id = f"routine_{uuid.uuid4().hex[:12]}"

                from routine_module import Routine, RoutineStatus, RoutineFrequency, RoutineSource
                routine = Routine(
                    id=routine_id,
                    user_id="user_patient",
                    task=task,
                    frequency=RoutineFrequency(frequency.lower()),
                    time_of_day=time_of_day.lower(),
                    status=RoutineStatus.APPROVED,
                    source=RoutineSource.CONVERSATION,
                    original_text=original,
                    notes="Auto-approved (simple/one-time task)",
                    approved_at=time.time(),
                    approved_by="system_auto"
                )
                routine_manager.db.add_routine(routine)

                print(f"✅ Simple task AUTO-APPROVED to active routines!")
                print(f"   ID: {routine.id}")
                print(f"   Status: ACTIVE (no approval needed)")
                print(f"   Task: {task}")
                print(f"   Frequency: {frequency}")
                print(f"   Time: {time_of_day}")
                print(f"\n   👉 View in caregiver UI at: http://localhost:8000/\n")

            else:
                # Regular routine - needs caregiver approval
                routine = routine_manager.create_adaptive_routine(
                    user_id="user_patient",
                    task=task,
                    frequency=frequency,
                    time_of_day=time_of_day,
                    original_text=original,
                    notes="Auto-detected from conversation"
                )

                print(f"✅ Routine created (ID: {routine.id})")
                print(f"   Status: PENDING (waiting for caregiver approval)")
                print(f"   Task: {task}")
                print(f"   Frequency: {frequency}")
                print(f"   Time: {time_of_day}")
                print(f"\n   👉 View in caregiver UI at: http://localhost:8000/routines/pending\n")

        except Exception as e:
            print(f"❌ Failed to create routine: {e}")
            import traceback
            traceback.print_exc()

    # Initialize the threaded VoiceListener
    print("Starting voice listener...")
    print(f"\nSay 'kira' followed by your message!")
    print("Examples:")
    print("  • 'kira, what am I looking at?'")
    print("  • 'kira, who is this person?'")
    print("  • 'kira, where am I?'")
    print("  • 'kira, I'm feeling confused'")
    print("  • 'kira, tell me about my day'")
    print("\n" + "=" * 60 + "\n")

    voice_listener = VoiceListener(
        wake_word="kira",
        on_command=on_voice_command,
        on_routine_detected=on_routine_detected
    )
    voice_listener.start()

    # ----------------------------
    # Camera loop
    # ----------------------------
    # For smoother video: skip heavy detection on some frames
    frame_skip_counter = 0
    DETECTION_INTERVAL = 2  # Run heavy detection every N frames
    last_faces_data = []
    last_yolo_results = None

    while True:
        ok, frame, frame_info = camera_source.read()
        if not ok or frame is None:
            break

        vis = frame.copy()

        # Frame skip logic for smoother video
        frame_skip_counter += 1
        should_detect = (frame_skip_counter % DETECTION_INTERVAL == 0)

        # Face recognition (run every N frames)
        face_results = []
        all_face_embeddings = []  # For auto-enrollment

        if should_detect:
            faces = face_app.get(frame)
            last_faces_data = faces
        else:
            faces = last_faces_data

        for f in faces:
            x1, y1, x2, y2 = map(int, f.bbox)
            emb = f.normed_embedding.astype(np.float32)
            best_name, sim = best_match(emb, names, embs)

            # Store for auto-enrollment (embedding + bbox)
            all_face_embeddings.append((emb, (x1, y1, x2, y2)))

            if best_name is not None and sim >= FACE_SIM_THRESHOLD:
                rel = meta.get(best_name, {}).get("relationship", "known person")
                face_results.append((best_name, rel, sim))

                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 255, 0), 2)
                label = f"{best_name} ({rel})"
                cv2.putText(
                    vis, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2
                )
            else:
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 165, 255), 2)
                cv2.putText(
                    vis, "Unknown", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2
                )

        last_faces = face_results

        # Process unknown faces for auto-enrollment (prompts when someone leaves)
        unknown_face_ids = auto_enrollment.process_frame_faces(
            known_faces=face_results,
            all_detected_faces=all_face_embeddings,
            frame=frame,
            known_embeddings=embs,
            known_names=names,
            similarity_threshold=FACE_SIM_THRESHOLD
        )

        # Show unknown face count on screen
        if len(unknown_face_ids) > 0:
            unknown_count_text = f"Unknown: {len(unknown_face_ids)} (listening...)"
            cv2.putText(
                vis, unknown_count_text, (10, frame.shape[0] - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2
            )

        # Object detection (run every N frames for smoother video)
        if should_detect:
            last_yolo_results = yolo.predict(frame, imgsz=960, conf=0.35, verbose=False)[0]

        yolo_results = last_yolo_results

        # Build scene state
        last_scene = scene_narrator.build_scene_state_from_vision(
            yolo_results=yolo_results if yolo_results else None,
            face_results=face_results,
            frame_shape=frame.shape
        )

        # Minimal overlay
        if show_minimal_labels:
            labels = scene_narrator.get_minimal_labels(last_scene)
            stress_level = comfort_module.get_stress_level()
            if stress_level > 0.3:
                labels.append(f"Stress: {stress_level:.0%}")

            y_offset = 30
            for label in labels:
                cv2.putText(vis, label, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.putText(vis, label, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
                y_offset += 30

        # Show
        cv2.imshow("Kira - Conversational AI Assistant", vis)

        # Keyboard controls (voice handled by threaded listener)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("m"):
            show_minimal_labels = not show_minimal_labels
        elif key == ord("r"):
            orchestrator.reset_conversation()
            print("🔄 Conversation reset")

    # Cleanup
    voice_listener.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Kira - Conversational AI Assistant")
    parser.add_argument("--source", type=str, default="webcam", choices=["webcam", "rtsp", "file"])
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--url", type=str, default="")
    parser.add_argument("--path", type=str, default="")
    parser.add_argument("--loop", action="store_true")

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
        main(camera_source)
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
