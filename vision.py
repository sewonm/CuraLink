import os
import json
import time
import argparse
import cv2
import numpy as np

from ultralytics import YOLO
from insightface.app import FaceAnalysis
from camera_source import create_camera_source, CameraSource

# ----------------------------
# Config
# ----------------------------
DB_DIR = "face_db"
META_PATH = os.path.join(DB_DIR, "meta.json")
EMB_PATH = os.path.join(DB_DIR, "embeddings.npz")

CAM_INDEX = 0
FACE_SIM_THRESHOLD = 0.30  # lower = stricter (typical: 0.30–0.45)
ENROLL_SAMPLES = 10        # how many frames to average for enrollment
ENROLL_COOLDOWN_S = 2.0

RECOG_THRESHOLD = 0.50
OVERWRITE_THRESHOLD = 0.70

# ----------------------------
# Helpers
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

def save_db(meta, names, embs):
    with open(META_PATH, "w") as f:
        json.dump(meta, f, indent=2)
    np.savez(EMB_PATH, names=np.array(names, dtype=object), embs=embs.astype(np.float32))

def l2_normalize(x, eps=1e-9):
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    return x / (n + eps)

def best_match(face_emb, names, embs):
    """Return (best_name, best_sim) using cosine similarity."""
    if len(names) == 0:
        return None, -1.0
    face_emb = l2_normalize(face_emb.reshape(1, -1))
    embs_n = l2_normalize(embs)
    sims = (embs_n @ face_emb.T).reshape(-1)  # cosine similarity
    idx = int(np.argmax(sims))
    return names[idx], float(sims[idx])

def draw_label(img, x1, y1, text, bg=(0, 0, 0)):
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.6
    thickness = 2
    (tw, th), baseline = cv2.getTextSize(text, font, scale, thickness)
    y1 = max(y1, th + 6)
    cv2.rectangle(img, (x1, y1 - th - 10), (x1 + tw + 8, y1), bg, -1)
    cv2.putText(img, text, (x1 + 4, y1 - 6), font, scale, (255, 255, 255), thickness, cv2.LINE_AA)

# ----------------------------
# Main
# ----------------------------
def main(camera_source: CameraSource):
    ensure_db()
    meta, names, embs = load_db()

    # YOLO object detector (small + fast model)
    yolo = YOLO("yolov8n.pt")

    # Face analysis (detection + embeddings)
    face_app = FaceAnalysis(name="buffalo_l")
    face_app.prepare(ctx_id=0, det_size=(640, 640))  # ctx_id=0 uses GPU if available, else CPU

    print("\nControls:")
    print("  e  -> enroll the largest visible face (will prompt for name + relationship)")
    print("  q  -> quit\n")

    last_enroll_time = 0.0
    fps_start = time.time()
    fps_frames = 0

    # For smoother video: skip detection on some frames
    frame_skip_counter = 0
    DETECTION_INTERVAL = 2  # Run heavy detection every N frames
    last_faces = []
    last_yolo_results = None

    while True:
        ok, frame, frame_info = camera_source.read()
        if not ok:
            time.sleep(0.1)  # Brief pause if frame read fails
            continue

        # FPS tracking
        fps_frames += 1
        if fps_frames % 30 == 0:
            elapsed = time.time() - fps_start
            current_fps = fps_frames / elapsed
            print(f"[FPS: {current_fps:.1f}] Frame {frame_info.frame_number if frame_info else fps_frames}")
            fps_start = time.time()
            fps_frames = 0

        # Work on a copy for overlays
        vis = frame.copy()

        # ----------------------------
        # Face detection + recognition (run every N frames for smoother video)
        # ----------------------------
        frame_skip_counter += 1
        should_detect = (frame_skip_counter % DETECTION_INTERVAL == 0)

        if should_detect:
            faces = face_app.get(frame)  # expects BGR, returns list of Face objects

            # Sort faces by area so "largest face" is first (useful for enrollment)
            def face_area(f):
                x1, y1, x2, y2 = map(int, f.bbox)
                return max(0, x2 - x1) * max(0, y2 - y1)

            last_faces = sorted(faces, key=face_area, reverse=True)

        # Draw recognized faces (use last detected faces)
        for f in last_faces:
            x1, y1, x2, y2 = map(int, f.bbox)
            emb = f.normed_embedding.astype(np.float32)  # already normalized by insightface

            best_name, sim = best_match(emb, names, embs)
            if best_name is not None and sim >= FACE_SIM_THRESHOLD:
                rel = meta.get(best_name, {}).get("relationship", "known person")
                label = f"{best_name} ({rel})  sim={sim:.2f}"
                box_color = (0, 200, 0)
            else:
                label = f"Unknown  sim={sim:.2f}" if best_name else "Unknown"
                box_color = (0, 165, 255)

            cv2.rectangle(vis, (x1, y1), (x2, y2), box_color, 2)
            draw_label(vis, x1, y1, label, bg=(0, 0, 0))

        # ----------------------------
        # Object detection (YOLO) - run every N frames for smoother video
        # ----------------------------
        if should_detect:
            last_yolo_results = yolo.predict(frame, imgsz=960, conf=0.35, verbose=False)[0]

        # Draw object detections (use last results)
        if last_yolo_results:
            for b in last_yolo_results.boxes:
                x1, y1, x2, y2 = map(int, b.xyxy[0].tolist())
                cls = int(b.cls[0].item())
                conf = float(b.conf[0].item())
                name = last_yolo_results.names.get(cls, str(cls))
                cv2.rectangle(vis, (x1, y1), (x2, y2), (255, 120, 0), 2)
                draw_label(vis, x1, y1, f"{name} {conf:.2f}", bg=(0, 0, 0))

        # ----------------------------
        # Show
        # ----------------------------
        cv2.imshow("Alz Assist Demo (faces + objects)", vis)

        # Minimal delay for smoother video (1ms is standard, but we can make it even faster)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

        # Enrollment: grab largest face, average embeddings over several frames
        if key == ord("e"):
            now = time.time()
            if now - last_enroll_time < ENROLL_COOLDOWN_S:
                print("Enroll cooldown—try again in a moment.")
                continue
            last_enroll_time = now

            if len(faces_sorted) == 0:
                print("No face detected—move closer / improve lighting.")
                continue

            target_face = faces_sorted[0]

            # Check if this face already matches someone
            existing_name, sim = find_existing_identity(
                target_face.normed_embedding.astype(np.float32),
                names,
                embs,
                FACE_SIM_THRESHOLD
            )

            if existing_name:
                print(f"Detected {existing_name} (sim={sim:.2f}). Updating their embedding.")
                person_name = existing_name
                relationship = meta.get(person_name, {}).get("relationship", "known person")
            else:
                person_name = input("Enter name to enroll (e.g., Sarah): ").strip()
                if not person_name:
                    print("No name entered.")
                    continue
                relationship = input("Enter relationship (e.g., daughter, caregiver): ").strip() or "known person"

            print(f"Enrolling {person_name} ({relationship})... hold still.")
            collected = []

            for _ in range(ENROLL_SAMPLES):
                ok2, fr2, _ = camera_source.read()
                if not ok2:
                    continue
                faces2 = face_app.get(fr2)
                if len(faces2) == 0:
                    continue
                faces2 = sorted(faces2, key=lambda f: (f.bbox[2]-f.bbox[0])*(f.bbox[3]-f.bbox[1]), reverse=True)
                collected.append(faces2[0].normed_embedding.astype(np.float32))
                cv2.waitKey(30)

            if len(collected) < max(3, ENROLL_SAMPLES // 3):
                print("Not enough good samples—try again.")
                continue

            avg_emb = l2_normalize(np.mean(np.stack(collected), axis=0)).astype(np.float32)

            if person_name in names:
                idx = names.index(person_name)
                embs[idx] = avg_emb
            else:
                names.append(person_name)
                embs = np.vstack([embs, avg_emb.reshape(1, -1)])

            meta[person_name] = {
                "relationship": relationship,
                "updated_at": time.time()
            }

            save_db(meta, names, embs)
            print(f"Saved/updated: {person_name} ({relationship})")


    camera_source.release()
    cv2.destroyAllWindows()

def find_existing_identity(face_emb, names, embs, threshold):
    """
    Returns (name, sim) if face matches an existing identity above threshold,
    else (None, best_sim).
    """
    if len(names) == 0:
        return None, -1.0

    face_emb = l2_normalize(face_emb.reshape(1, -1))
    embs_n = l2_normalize(embs)
    sims = (embs_n @ face_emb.T).reshape(-1)

    idx = int(np.argmax(sims))
    best_sim = float(sims[idx])

    if best_sim >= threshold:
        return names[idx], best_sim
    return None, best_sim


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Alzheimer's Assistant - Vision Pipeline with Multiple Camera Sources",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Local webcam (default)
  python vision.py --source webcam --index 0

  # iPhone via RTSP (use app like "RTSP Camera" or "IP Webcam")
  python vision.py --source rtsp --url "rtsp://192.168.1.100:8554/live"

  # Video file for demo/testing
  python vision.py --source file --path demo.mp4 --loop --speed 1.0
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
        help="RTSP stream URL (required for --source rtsp)"
    )

    parser.add_argument(
        "--path",
        type=str,
        default="",
        help="Video file path (required for --source file)"
    )

    parser.add_argument(
        "--loop",
        action="store_true",
        help="Loop video file (only for --source file)"
    )

    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Playback speed multiplier for video file (default: 1.0)"
    )

    args = parser.parse_args()

    # Validate arguments
    if args.source == "rtsp" and not args.url:
        parser.error("--url is required when --source is rtsp")
    if args.source == "file" and not args.path:
        parser.error("--path is required when --source is file")

    # Create camera source
    try:
        camera_source = create_camera_source(
            source_type=args.source,
            device_index=args.index,
            rtsp_url=args.url,
            file_path=args.path,
            loop=args.loop,
            playback_speed=args.speed
        )

        print(f"\n{'='*60}")
        print(f"Starting Alzheimer's Assistant Vision Pipeline")
        print(f"Source: {args.source}")
        if args.source == "webcam":
            print(f"Device Index: {args.index}")
        elif args.source == "rtsp":
            print(f"RTSP URL: {args.url}")
        elif args.source == "file":
            print(f"File Path: {args.path}")
            print(f"Loop: {args.loop}, Speed: {args.speed}x")
        print(f"{'='*60}\n")

        main(camera_source)

    except Exception as e:
        print(f"\nError: {e}")
        parser.print_help()
        exit(1)
