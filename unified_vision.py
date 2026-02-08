"""
Unified Vision System - Implements Scenarios 1, 2, and 4

Scenario 1: "What am I looking at?" - Context-aware environment description
Scenario 2: "Who is this?" - Face recognition with relationship context
Scenario 4: "Where am I?" - Location/orientation with reassurance
"""

import os
import json
import time
import argparse
import cv2
import numpy as np
from typing import Optional, List, Tuple, Dict, Any
from dataclasses import dataclass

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
ENROLL_SAMPLES = 10
ENROLL_COOLDOWN_S = 2.0

# Response cooldowns
NARRATION_COOLDOWN = 10.0
FACE_RECOGNITION_COOLDOWN = 5.0
LOCATION_COOLDOWN = 10.0


# ----------------------------
# Location/Orientation Module (Scenario 4)
# ----------------------------
@dataclass
class LocationContext:
    """Context for location/orientation responses."""
    place: str = "home"  # "home", "neighborhood", "unknown"
    address: Optional[str] = None
    is_safe: bool = True
    familiar: bool = True


class LocationOrientationModule:
    """
    Handles Scenario 4: "Where am I?"

    Provides reassuring location/orientation responses.
    """

    def __init__(self, use_llm: bool = False):
        self.use_llm = use_llm
        self.llm_manager = None

        if use_llm:
            try:
                from llm_module import LLMManager
                self.llm_manager = LLMManager()
            except:
                self.use_llm = False

    def get_location_context(self, scene: SceneState) -> LocationContext:
        """
        Determine location context from scene.

        For now, uses simple heuristics. In production:
        - GPS coordinates
        - Geofencing (home vs not-home)
        - Familiar location database
        """
        # For demo: assume we're at home if we recognize the place
        is_home = scene.place in ["living room", "kitchen", "bedroom", "bathroom"]

        return LocationContext(
            place="home" if is_home else "neighborhood",
            is_safe=True,  # In geofenced area
            familiar=is_home
        )

    def generate_location_response(
        self,
        scene: SceneState,
        location_context: LocationContext
    ) -> str:
        """
        Generate reassuring location response for Scenario 4.

        Key principles:
        - Reassurance > accuracy
        - No GPS coordinates (too technical)
        - Emotional grounding
        """
        if self.use_llm and self.llm_manager:
            return self._generate_llm_location_response(scene, location_context)
        else:
            return self._generate_template_location_response(scene, location_context)

    def _generate_template_location_response(
        self,
        scene: SceneState,
        location_context: LocationContext
    ) -> str:
        """Template-based location response (no LLM)."""
        parts = []

        if location_context.place == "home":
            # At home
            if scene.place != "unknown":
                parts.append(f"You're at home, in your {scene.place}.")
            else:
                parts.append("You're at home.")

            # Add familiar objects for grounding
            if scene.objects:
                familiar_obj = scene.objects[0]["label"]
                parts.append(f"You can see your {familiar_obj}.")

        else:
            # Not home but in neighborhood
            parts.append("You're in your neighborhood.")
            parts.append("You're close to home.")

        # Always reassure
        parts.append("Everything is okay.")

        return " ".join(parts)

    def _generate_llm_location_response(
        self,
        scene: SceneState,
        location_context: LocationContext
    ) -> str:
        """LLM-based location response."""
        system = (
            "You are helping someone with memory impairment understand where they are. "
            "Be very reassuring and calming. Focus on emotional safety, not technical details. "
            "Keep it brief (1-2 sentences)."
        )

        prompt = f"""
        The person is asking "Where am I?"

        Location: {location_context.place}
        Room: {scene.place}
        Objects visible: {', '.join([o['label'] for o in scene.objects[:3]])}
        People present: {', '.join([p['name'] for p in scene.people])}

        Provide a reassuring, brief response that helps them feel oriented and safe.
        """

        try:
            return self.llm_manager.generate(prompt, system)
        except:
            return self._generate_template_location_response(scene, location_context)


# ----------------------------
# Face Recognition Module (Scenario 2)
# ----------------------------
class FaceRecognitionModule:
    """
    Handles Scenario 2: "Who is this?"

    Provides context-aware face recognition responses.
    """

    def __init__(self, use_llm: bool = False):
        self.use_llm = use_llm
        self.llm_manager = None

        if use_llm:
            try:
                from llm_module import LLMManager, generate_face_recognition_response
                self.llm_manager = LLMManager()
                self.generate_recognition_response = generate_face_recognition_response
            except:
                self.use_llm = False

    def identify_person_in_focus(
        self,
        faces: List[Tuple[str, str, float]],  # [(name, relationship, confidence)]
        frame_shape: Tuple[int, int, int]
    ) -> Optional[Tuple[str, str, float]]:
        """
        Identify the person most likely being asked about.

        For now: returns the face with highest confidence.
        In production: could use gaze detection, pointing, etc.
        """
        if not faces:
            return None

        # Sort by confidence, return best
        sorted_faces = sorted(faces, key=lambda x: x[2], reverse=True)
        return sorted_faces[0]

    def generate_recognition_response(
        self,
        name: Optional[str],
        relationship: Optional[str],
        confidence: float,
        context: Optional[str] = None
    ) -> str:
        """
        Generate face recognition response for Scenario 2.
        """
        if name is None:
            # Unknown person
            return self._generate_unknown_response()

        if self.use_llm and self.llm_manager:
            return self._generate_llm_recognition_response(name, relationship, context)
        else:
            return self._generate_template_recognition_response(name, relationship, context)

    def _generate_unknown_response(self) -> str:
        """Response for unknown person."""
        return "I don't recognize this person yet. Would you like to tell me who they are?"

    def _generate_template_recognition_response(
        self,
        name: str,
        relationship: str,
        context: Optional[str]
    ) -> str:
        """Template-based recognition response."""
        parts = []

        # Basic introduction
        parts.append(f"This is {name}, your {relationship}.")

        # Add context if available
        if context:
            parts.append(context)

        return " ".join(parts)

    def _generate_llm_recognition_response(
        self,
        name: str,
        relationship: str,
        context: Optional[str]
    ) -> str:
        """LLM-based recognition response."""
        try:
            from llm_module import generate_face_recognition_response
            return generate_face_recognition_response(
                name=name,
                relationship=relationship,
                context=context,
                llm_manager=self.llm_manager
            )
        except:
            return self._generate_template_recognition_response(name, relationship, context)


# ----------------------------
# Face DB Helpers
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
    if len(names) == 0:
        return None, -1.0
    face_emb = l2_normalize(face_emb.reshape(1, -1))
    embs_n = l2_normalize(embs)
    sims = (embs_n @ face_emb.T).reshape(-1)
    idx = int(np.argmax(sims))
    return names[idx], float(sims[idx])


def find_existing_identity(face_emb, names, embs, threshold):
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


# ----------------------------
# Main Loop
# ----------------------------
def main(camera_source: CameraSource, use_llm: bool = False):
    """
    Unified vision system handling Scenarios 1, 2, and 4.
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

    print("\n" + "="*60)
    print("Unified Vision System - Scenarios 1, 2, 4")
    print("="*60)
    print("\nControls:")
    print("  1 / SPACE  -> Scenario 1: 'What am I looking at?'")
    print("  2          -> Scenario 2: 'Who is this?'")
    print("  4          -> Scenario 4: 'Where am I?'")
    print("  e          -> Enroll face")
    print("  m          -> Toggle minimal labels")
    print("  q          -> Quit\n")

    # Cooldown timers
    last_narration_time = 0.0
    last_recognition_time = 0.0
    last_location_time = 0.0
    last_enroll_time = 0.0

    show_minimal_labels = True
    last_scene: Optional[SceneState] = None
    last_faces: List[Tuple[str, str, float]] = []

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
            x1, y1, x2, y2 = map(int, f.bbox)
            emb = f.normed_embedding.astype(np.float32)
            best_name, sim = best_match(emb, names, embs)

            if best_name is not None and sim >= FACE_SIM_THRESHOLD:
                rel = meta.get(best_name, {}).get("relationship", "known person")
                face_results.append((best_name, rel, sim))

                # Draw simple box for recognized faces
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 255, 0), 2)
                label = f"{best_name} ({rel})"
                cv2.putText(vis, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX,
                           0.6, (0, 255, 0), 2)
            else:
                # Draw box for unknown faces
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 165, 255), 2)
                cv2.putText(vis, "Unknown", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX,
                           0.6, (0, 165, 255), 2)

        last_faces = face_results

        # ----------------------------
        # Object detection
        # ----------------------------
        yolo_results = yolo.predict(frame, imgsz=960, conf=0.35, verbose=False)[0]

        # ----------------------------
        # Build scene state
        # ----------------------------
        last_scene = scene_narrator.build_scene_state_from_vision(
            yolo_results=yolo_results,
            face_results=face_results,
            frame_shape=frame.shape
        )

        # ----------------------------
        # Minimal overlay
        # ----------------------------
        if show_minimal_labels:
            labels = scene_narrator.get_minimal_labels(last_scene)
            draw_minimal_overlay(vis, labels, position="top_left")

        # ----------------------------
        # Show
        # ----------------------------
        cv2.imshow("Unified Vision System (Scenarios 1, 2, 4)", vis)

        # ----------------------------
        # Keyboard controls
        # ----------------------------
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break

        elif key == ord('m'):
            show_minimal_labels = not show_minimal_labels
            print(f"Minimal labels: {'ON' if show_minimal_labels else 'OFF'}")

        # Scenario 1: "What am I looking at?"
        elif key == ord('1') or key == ord(' '):
            now = time.time()
            if now - last_narration_time >= NARRATION_COOLDOWN:
                last_narration_time = now

                print("\n" + "-"*60)
                print("Scenario 1: What am I looking at?")
                print("-"*60)

                narration = scene_narrator.generate_narration(last_scene)
                print(f"AI: {narration}")

                audio_path = scene_narrator.speak_narration(narration)
                if audio_path:
                    print(f"🔊 Audio: {audio_path}")
                    try:
                        import platform, subprocess
                        if platform.system() == "Darwin":
                            subprocess.Popen(["afplay", audio_path],
                                           stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL)
                    except:
                        pass

                print("-"*60 + "\n")
            else:
                remaining = NARRATION_COOLDOWN - (now - last_narration_time)
                print(f"⏳ Wait {remaining:.0f}s...")

        # Scenario 2: "Who is this?"
        elif key == ord('2'):
            now = time.time()
            if now - last_recognition_time >= FACE_RECOGNITION_COOLDOWN:
                last_recognition_time = now

                print("\n" + "-"*60)
                print("Scenario 2: Who is this?")
                print("-"*60)

                person = face_recognizer.identify_person_in_focus(
                    last_faces, frame.shape
                )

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
                        print(f"🔊 Audio: {audio_path}")
                        try:
                            import platform, subprocess
                            if platform.system() == "Darwin":
                                subprocess.Popen(["afplay", audio_path],
                                               stdout=subprocess.DEVNULL,
                                               stderr=subprocess.DEVNULL)
                        except:
                            pass
                else:
                    response = "I don't see anyone in the frame right now."
                    print(f"AI: {response}")

                print("-"*60 + "\n")
            else:
                remaining = FACE_RECOGNITION_COOLDOWN - (now - last_recognition_time)
                print(f"⏳ Wait {remaining:.0f}s...")

        # Scenario 4: "Where am I?"
        elif key == ord('4'):
            now = time.time()
            if now - last_location_time >= LOCATION_COOLDOWN:
                last_location_time = now

                print("\n" + "-"*60)
                print("Scenario 4: Where am I?")
                print("-"*60)

                location_context = location_module.get_location_context(last_scene)
                response = location_module.generate_location_response(
                    last_scene, location_context
                )

                print(f"AI: {response}")

                audio_path = scene_narrator.speak_narration(response)
                if audio_path:
                    print(f"🔊 Audio: {audio_path}")
                    try:
                        import platform, subprocess
                        if platform.system() == "Darwin":
                            subprocess.Popen(["afplay", audio_path],
                                           stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL)
                    except:
                        pass

                print("-"*60 + "\n")
            else:
                remaining = LOCATION_COOLDOWN - (now - last_location_time)
                print(f"⏳ Wait {remaining:.0f}s...")

        # Enroll face
        elif key == ord('e'):
            now = time.time()
            if now - last_enroll_time < ENROLL_COOLDOWN_S:
                print("Enroll cooldown—try again in a moment.")
                continue
            last_enroll_time = now

            if len(faces) == 0:
                print("No face detected—move closer / improve lighting.")
                continue

            # Sort by area, use largest
            faces_sorted = sorted(faces,
                                 key=lambda f: (f.bbox[2]-f.bbox[0])*(f.bbox[3]-f.bbox[1]),
                                 reverse=True)
            target_face = faces_sorted[0]

            # Check existing
            existing_name, sim = find_existing_identity(
                target_face.normed_embedding.astype(np.float32),
                names, embs, FACE_SIM_THRESHOLD
            )

            if existing_name:
                print(f"Detected {existing_name} (sim={sim:.2f}). Updating embedding.")
                person_name = existing_name
                relationship = meta.get(person_name, {}).get("relationship", "known person")
            else:
                person_name = input("Enter name: ").strip()
                if not person_name:
                    print("No name entered.")
                    continue
                relationship = input("Enter relationship: ").strip() or "known person"

            print(f"Enrolling {person_name} ({relationship})... hold still.")
            collected = []

            for _ in range(ENROLL_SAMPLES):
                ok2, fr2, _ = camera_source.read()
                if not ok2:
                    continue
                faces2 = face_app.get(fr2)
                if len(faces2) == 0:
                    continue
                faces2 = sorted(faces2,
                               key=lambda f: (f.bbox[2]-f.bbox[0])*(f.bbox[3]-f.bbox[1]),
                               reverse=True)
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

            # Add notes field for context
            meta[person_name] = {
                "relationship": relationship,
                "updated_at": time.time(),
                "notes": None  # Can be added via caregiver UI later
            }

            save_db(meta, names, embs)
            print(f"Saved: {person_name} ({relationship}).")

    camera_source.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Unified Vision System - Scenarios 1, 2, 4",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Implements three key scenarios:
  1. "What am I looking at?" - Context-aware environment description
  2. "Who is this?" - Face recognition with relationship context
  4. "Where am I?" - Location/orientation with reassurance

Controls:
  1 / SPACE - Scenario 1: "What am I looking at?"
  2         - Scenario 2: "Who is this?"
  4         - Scenario 4: "Where am I?"
  e         - Enroll new face
  m         - Toggle minimal labels
  q         - Quit

Examples:
  # Basic (templates, no LLM)
  python unified_vision.py --source webcam --index 0

  # With LLM (better quality)
  python unified_vision.py --source webcam --index 0 --llm

  # With iPhone
  python unified_vision.py --source rtsp --url "rtsp://192.168.1.100:8554/live"
        """
    )

    parser.add_argument("--source", type=str, default="webcam",
                       choices=["webcam", "rtsp", "file"])
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--url", type=str, default="")
    parser.add_argument("--path", type=str, default="")
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--llm", action="store_true",
                       help="Use LLM for narration")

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

        print(f"\n{'='*60}")
        print("Unified Vision System")
        print(f"{'='*60}\n")
        print(f"Source: {args.source}")
        print(f"Mode: {'LLM' if args.llm else 'Templates'}\n")

        main(camera_source, use_llm=args.llm)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
