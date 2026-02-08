"""
Integrated Vision + Narrator system.

Implements Scenario 1: "What am I looking at?"

Combines:
- vision.py: YOLO + Face recognition
- scene_narrator.py: Context-aware descriptions
- TTS: Audio output
"""

import os
import json
import time
import argparse
import cv2
import numpy as np
from typing import Optional

from ultralytics import YOLO
from insightface.app import FaceAnalysis
from camera_source import create_camera_source, CameraSource
from scene_narrator import SceneNarrator, SceneState, draw_minimal_overlay

# ----------------------------
# Config
# ----------------------------
DB_DIR = "face_db"
META_PATH = os.path.join(DB_DIR, "meta.json")
EMB_PATH = os.path.join(DB_DIR, "embeddings.npz")

FACE_SIM_THRESHOLD = 0.30

# Narration cooldown (don't narrate more than once per N seconds)
NARRATION_COOLDOWN = 10.0


# ----------------------------
# Face DB Helpers (from vision.py)
# ----------------------------
def ensure_db():
    os.makedirs(DB_DIR, exist_ok=True)
    if not os.path.exists(META_PATH):
        with open(META_PATH, "w") as f:
            json.dump({}, f, indent=2)


def load_db():
    with open(META_PATH, "r") as f:
        meta = json.load(f)

    if os.path.exists(EMB_PATH):
        data = np.load(EMB_PATH, allow_pickle=True)
        names = list(data["names"])
        embs = data["embs"].astype(np.float32)
    else:
        names, embs = [], np.zeros((0, 512), dtype=np.float32)

    return meta, names, embs


def l2_normalize(x, eps=1e-9):
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    return x / (n + eps)


def best_match(face_emb, names, embs):
    if len(names) == 0:
        return None, -1.0
    face_emb = l2_normalize(face_emb.reshape(1, -1))
    embs_n = l2_normalize(embs)
    sims = (embs_n @ face_emb.T).reshape(-1)
    idx = int(np.argmax(sims))
    return names[idx], float(sims[idx])


# ----------------------------
# Main Loop
# ----------------------------
def main(camera_source: CameraSource, use_llm: bool = False):
    """
    Main processing loop with integrated narration.

    Args:
        camera_source: Camera input source
        use_llm: Use LLM for narration (True) or templates (False)
    """
    ensure_db()
    meta, names, embs = load_db()

    # Initialize models
    print("Loading models...")
    yolo = YOLO("yolov8n.pt")
    face_app = FaceAnalysis(name="buffalo_l")
    face_app.prepare(ctx_id=0, det_size=(640, 640))

    # Initialize narrator
    narrator = SceneNarrator(use_llm=use_llm)

    print("\n" + "="*60)
    print("Vision + Narrator System")
    print("="*60)
    print("\nControls:")
    print("  SPACE  -> Narrate scene ('What am I looking at?')")
    print("  q      -> Quit")
    print("  m      -> Toggle minimal labels\n")

    last_narration_time = 0.0
    show_minimal_labels = True
    last_scene: Optional[SceneState] = None

    while True:
        ok, frame, frame_info = camera_source.read()
        if not ok:
            time.sleep(0.1)
            continue

        vis = frame.copy()

        # ----------------------------
        # Face detection + recognition
        # ----------------------------
        faces = face_app.get(frame)
        face_results = []  # [(name, relationship, confidence)]

        for f in faces:
            emb = f.normed_embedding.astype(np.float32)
            best_name, sim = best_match(emb, names, embs)

            if best_name is not None and sim >= FACE_SIM_THRESHOLD:
                rel = meta.get(best_name, {}).get("relationship", "known person")
                face_results.append((best_name, rel, sim))

        # ----------------------------
        # Object detection (YOLO)
        # ----------------------------
        yolo_results = yolo.predict(frame, imgsz=960, conf=0.35, verbose=False)[0]

        # ----------------------------
        # Build scene state
        # ----------------------------
        last_scene = narrator.build_scene_state_from_vision(
            yolo_results=yolo_results,
            face_results=face_results,
            frame_shape=frame.shape
        )

        # ----------------------------
        # Minimal overlay (optional)
        # ----------------------------
        if show_minimal_labels:
            labels = narrator.get_minimal_labels(last_scene)
            draw_minimal_overlay(vis, labels, position="top_left")

        # ----------------------------
        # Show
        # ----------------------------
        cv2.imshow("Vision + Narrator (Scenario 1)", vis)

        # ----------------------------
        # Keyboard controls
        # ----------------------------
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break

        elif key == ord('m'):
            show_minimal_labels = not show_minimal_labels
            status = "ON" if show_minimal_labels else "OFF"
            print(f"Minimal labels: {status}")

        elif key == ord(' '):  # SPACE - Narrate scene
            now = time.time()
            if now - last_narration_time >= NARRATION_COOLDOWN:
                last_narration_time = now

                print("\n" + "-"*60)
                print("User: What am I looking at?")
                print("-"*60)

                # Generate narration
                narration = narrator.generate_narration(last_scene)
                print(f"AI: {narration}")

                # Try TTS
                audio_path = narrator.speak_narration(narration)
                if audio_path:
                    print(f"🔊 Audio: {audio_path}")

                    # Auto-play on macOS
                    try:
                        import platform
                        import subprocess
                        if platform.system() == "Darwin":
                            subprocess.Popen(
                                ["afplay", audio_path],
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL
                            )
                    except:
                        pass

                print("-"*60 + "\n")
            else:
                remaining = NARRATION_COOLDOWN - (now - last_narration_time)
                print(f"⏳ Please wait {remaining:.0f} more seconds...")

    camera_source.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Vision + Narrator System (Scenario 1)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Implements Scenario 1: "What am I looking at?"

Features:
  • Real-time object and face detection
  • Context-aware scene narration
  • Text-to-speech output
  • Minimal on-screen labels

Controls:
  SPACE - "What am I looking at?" (generates narration)
  m     - Toggle minimal labels on/off
  q     - Quit

Examples:
  # With webcam and templates (no LLM needed)
  python vision_narrator.py --source webcam --index 0

  # With webcam and LLM narration
  python vision_narrator.py --source webcam --index 0 --llm

  # With iPhone via RTSP
  python vision_narrator.py --source rtsp --url "rtsp://192.168.1.100:8554/live"

  # With video file
  python vision_narrator.py --source file --path demo.mp4 --loop
        """
    )

    parser.add_argument(
        "--source",
        type=str,
        default="webcam",
        choices=["webcam", "rtsp", "file"],
        help="Camera source type (default: webcam)"
    )

    parser.add_argument(
        "--index",
        type=int,
        default=0,
        help="Webcam device index (default: 0)"
    )

    parser.add_argument(
        "--url",
        type=str,
        default="",
        help="RTSP stream URL"
    )

    parser.add_argument(
        "--path",
        type=str,
        default="",
        help="Video file path"
    )

    parser.add_argument(
        "--loop",
        action="store_true",
        help="Loop video file"
    )

    parser.add_argument(
        "--llm",
        action="store_true",
        help="Use LLM for narration (requires Ollama or OpenAI)"
    )

    args = parser.parse_args()

    # Validate
    if args.source == "rtsp" and not args.url:
        parser.error("--url required for rtsp source")
    if args.source == "file" and not args.path:
        parser.error("--path required for file source")

    # Create camera source
    try:
        camera_source = create_camera_source(
            source_type=args.source,
            device_index=args.index,
            rtsp_url=args.url,
            file_path=args.path,
            loop=args.loop
        )

        print(f"\n{'='*60}")
        print(f"Vision + Narrator System (Scenario 1)")
        print(f"{'='*60}\n")
        print(f"Source: {args.source}")
        print(f"Narration: {'LLM' if args.llm else 'Templates'}")

        if not args.llm:
            print("\nℹ️  Using template narration (no LLM required)")
            print("   For LLM narration, add --llm flag")
            print("   (requires: ollama pull llama3.2:3b)\n")

        main(camera_source, use_llm=args.llm)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
