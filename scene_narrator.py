"""
Scene Narrator - Implements Scenario 1: Context-aware environment description.

Bridges vision.py output with LLM narration and TTS.
"""

import cv2
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class SceneState:
    """Structured scene understanding."""

    # Visual elements
    objects: List[Dict[str, Any]]  # [{"label": "couch", "confidence": 0.8, "position": "front"}]
    people: List[Dict[str, Any]]   # [{"name": "Sarah", "relationship": "granddaughter"}]

    # Context
    place: str = "unknown"          # "living room", "kitchen", "bedroom"
    time_of_day: str = "daytime"   # "morning", "afternoon", "evening", "night"

    # Metadata
    timestamp: float = 0.0
    confidence: float = 0.0

    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()


class SceneNarrator:
    """
    Converts vision output to natural language descriptions.

    Implements Scenario 1: "What am I looking at?"
    """

    def __init__(self, use_llm: bool = True):
        """
        Initialize narrator.

        Args:
            use_llm: Use LLM for narration (True) or templates (False)
        """
        self.use_llm = use_llm
        self.llm_manager = None
        self.tts_manager = None

        # Initialize TTS separately - it's always useful even without LLM
        try:
            from tts_module import TTSManager
            self.tts_manager = TTSManager()
            logger.info(f"TTS backend: {self.tts_manager.get_active_backend()}")
        except Exception as e:
            logger.warning(f"TTS not available: {e}")

        # Initialize LLM only if requested
        if use_llm:
            try:
                from llm_module import LLMManager
                self.llm_manager = LLMManager()
                logger.info(f"LLM backend: {self.llm_manager.get_active_backend()}")
            except Exception as e:
                logger.warning(f"LLM not available, using templates: {e}")
                self.use_llm = False

    def build_scene_state_from_vision(
        self,
        yolo_results,
        face_results: List[Tuple[str, str, float]],  # [(name, relationship, confidence)]
        frame_shape: Tuple[int, int, int]
    ) -> SceneState:
        """
        Convert raw vision outputs to structured SceneState.

        Args:
            yolo_results: YOLO detection results
            face_results: List of (name, relationship, confidence) tuples
            frame_shape: (height, width, channels)

        Returns:
            SceneState with all detected elements
        """
        # Extract objects from YOLO
        objects = []
        if yolo_results is not None and len(yolo_results.boxes) > 0:
            frame_height, frame_width = frame_shape[:2]

            for box in yolo_results.boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                cls = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                label = yolo_results.names.get(cls, str(cls))

                # Determine position (simple heuristic)
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2

                if center_x < frame_width / 3:
                    position = "left"
                elif center_x > 2 * frame_width / 3:
                    position = "right"
                else:
                    position = "front"

                objects.append({
                    "label": label,
                    "confidence": conf,
                    "position": position
                })

        # Extract people
        people = []
        for name, relationship, conf in face_results:
            people.append({
                "name": name,
                "relationship": relationship,
                "confidence": conf
            })

        # Infer place from objects (simple heuristic)
        place = self._infer_place(objects)

        # Infer time of day from system clock
        time_of_day = self._infer_time_of_day()

        return SceneState(
            objects=objects,
            people=people,
            place=place,
            time_of_day=time_of_day
        )

    def _infer_place(self, objects: List[Dict]) -> str:
        """Infer room/place from detected objects."""
        labels = [obj["label"].lower() for obj in objects]

        # Living room indicators
        living_room_items = ["couch", "sofa", "tv", "television", "chair", "remote"]
        if any(item in labels for item in living_room_items):
            return "living room"

        # Kitchen indicators
        kitchen_items = ["refrigerator", "oven", "microwave", "sink", "stove"]
        if any(item in labels for item in kitchen_items):
            return "kitchen"

        # Bedroom indicators
        bedroom_items = ["bed", "pillow", "nightstand"]
        if any(item in labels for item in bedroom_items):
            return "bedroom"

        # Bathroom indicators
        bathroom_items = ["toilet", "sink", "bathtub", "shower"]
        if any(item in labels for item in bathroom_items):
            return "bathroom"

        return "room"

    def _infer_time_of_day(self) -> str:
        """Infer time of day from system clock."""
        import datetime
        hour = datetime.datetime.now().hour

        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 21:
            return "evening"
        else:
            return "night"

    def generate_narration(self, scene: SceneState) -> str:
        """
        Generate natural language narration of the scene.

        Implements Scenario 1 response format.
        """
        if self.use_llm and self.llm_manager:
            return self._generate_llm_narration(scene)
        else:
            return self._generate_template_narration(scene)

    def _generate_llm_narration(self, scene: SceneState) -> str:
        """Generate narration using LLM."""
        from llm_module import generate_scene_narration

        try:
            return generate_scene_narration(
                people=scene.people,
                objects=scene.objects,
                place=scene.place,
                time_of_day=scene.time_of_day,
                llm_manager=self.llm_manager
            )
        except Exception as e:
            logger.error(f"LLM narration failed: {e}")
            return self._generate_template_narration(scene)

    def _generate_template_narration(self, scene: SceneState) -> str:
        """Generate narration using templates (no LLM needed)."""

        # Start with location
        parts = [f"You're in your {scene.place}."]

        # Add objects with positions
        if scene.objects:
            # Group by position
            front_objects = [o for o in scene.objects if o["position"] == "front"]
            left_objects = [o for o in scene.objects if o["position"] == "left"]
            right_objects = [o for o in scene.objects if o["position"] == "right"]

            object_parts = []
            if front_objects:
                labels = ", ".join([o["label"] for o in front_objects[:2]])
                object_parts.append(f"a {labels} in front of you")
            if left_objects:
                labels = ", ".join([o["label"] for o in left_objects[:2]])
                object_parts.append(f"a {labels} to your left")
            if right_objects:
                labels = ", ".join([o["label"] for o in right_objects[:2]])
                object_parts.append(f"a {labels} to your right")

            if object_parts:
                parts.append("There's " + ", and ".join(object_parts) + ".")

        # Add people
        if scene.people:
            names = [f"{p['name']} ({p['relationship']})" for p in scene.people]
            if len(names) == 1:
                parts.append(f"You're with {names[0]}.")
            else:
                parts.append(f"You're with {', '.join(names)}.")

        # Add time of day
        if scene.time_of_day != "unknown":
            parts.append(f"It's {scene.time_of_day}.")

        # Always end with reassurance
        parts.append("You're safe.")

        return " ".join(parts)

    def speak_narration(self, text: str, output_path: Optional[str] = None) -> Optional[str]:
        """
        Convert narration text to speech.

        Returns:
            Path to audio file, or None if TTS unavailable
        """
        if self.tts_manager:
            try:
                return self.tts_manager.speak(text, output_path)
            except Exception as e:
                logger.error(f"TTS failed: {e}")
                return None
        return None

    def get_minimal_labels(self, scene: SceneState) -> List[str]:
        """
        Get minimal on-screen labels (not full bounding boxes).

        Returns labels like: ["Living room", "Daytime", "Sarah (granddaughter)"]
        """
        labels = []

        # Place
        if scene.place != "unknown":
            labels.append(scene.place.title())

        # Time of day
        if scene.time_of_day != "unknown":
            labels.append(scene.time_of_day.title())

        # People (names only, not "person detected")
        for person in scene.people:
            labels.append(f"{person['name']} ({person['relationship']})")

        return labels


def draw_minimal_overlay(
    frame,
    labels: List[str],
    position: str = "top_left"
) -> None:
    """
    Draw minimal, non-intrusive labels on frame.

    Style: Soft text, no bounding boxes, corner placement.

    Args:
        frame: OpenCV frame to draw on
        labels: List of text labels
        position: "top_left", "top_right", "bottom_left", "bottom_right"
    """
    if not labels:
        return

    # Style
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.7
    font_thickness = 2
    text_color = (255, 255, 255)  # White
    bg_color = (0, 0, 0)  # Black
    bg_alpha = 0.6  # Semi-transparent
    padding = 10
    line_spacing = 30

    # Combine labels with separator
    combined_text = " · ".join(labels)

    # Get text size
    (text_width, text_height), baseline = cv2.getTextSize(
        combined_text, font, font_scale, font_thickness
    )

    # Calculate position
    h, w = frame.shape[:2]

    if position == "top_left":
        x = padding
        y = padding + text_height
    elif position == "top_right":
        x = w - text_width - padding * 2
        y = padding + text_height
    elif position == "bottom_left":
        x = padding
        y = h - padding
    else:  # bottom_right
        x = w - text_width - padding * 2
        y = h - padding

    # Draw semi-transparent background
    overlay = frame.copy()
    cv2.rectangle(
        overlay,
        (x - padding, y - text_height - padding),
        (x + text_width + padding, y + padding),
        bg_color,
        -1
    )
    cv2.addWeighted(overlay, bg_alpha, frame, 1 - bg_alpha, 0, frame)

    # Draw text
    cv2.putText(
        frame,
        combined_text,
        (x, y),
        font,
        font_scale,
        text_color,
        font_thickness,
        cv2.LINE_AA
    )


# Example usage / test
if __name__ == "__main__":
    import sys

    # Create narrator
    narrator = SceneNarrator(use_llm=False)  # Use templates for demo

    # Simulate scene state
    scene = SceneState(
        objects=[
            {"label": "couch", "confidence": 0.85, "position": "front"},
            {"label": "window", "confidence": 0.72, "position": "left"},
            {"label": "tv", "confidence": 0.68, "position": "right"},
        ],
        people=[
            {"name": "Sarah", "relationship": "granddaughter", "confidence": 0.89}
        ],
        place="living room",
        time_of_day="afternoon"
    )

    # Generate narration
    print("\n" + "="*60)
    print("Scenario 1: What am I looking at?")
    print("="*60 + "\n")

    narration = narrator.generate_narration(scene)
    print(f"AI: {narration}\n")

    # Get minimal labels
    labels = narrator.get_minimal_labels(scene)
    print(f"On-screen labels: {' · '.join(labels)}\n")

    # Try TTS
    print("Attempting TTS...")
    audio_path = narrator.speak_narration(narration)
    if audio_path:
        print(f"✓ Audio generated: {audio_path}")
        print("  Play with: afplay <file> (macOS) or mpv <file>")
    else:
        print("⚠️  TTS not available")

    print("\n" + "="*60)
