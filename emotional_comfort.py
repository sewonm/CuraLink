"""
Emotional Comfort Module - Scenario 5

Provides:
- Stress detection from repeated anxious phrases
- Family voice playback for reassurance
- Calming message generation
- Emotional state tracking
"""

import os
import json
import time
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
from datetime import datetime
import random


# ----------------------------
# Configuration
# ----------------------------
VOICE_DB_DIR = "voice_recordings"
VOICE_META_PATH = os.path.join(VOICE_DB_DIR, "recordings.json")

# Stress detection thresholds
PHRASE_REPEAT_THRESHOLD = 3  # Same phrase 3+ times indicates stress
PHRASE_WINDOW_SECONDS = 300  # 5 minute window
STRESS_COOLDOWN_SECONDS = 600  # 10 minutes before detecting stress again

# Common anxious phrases (for detection)
ANXIOUS_PHRASES = [
    "where am i",
    "where is",
    "who are you",
    "i want to go home",
    "where's home",
    "i'm lost",
    "i don't know",
    "i'm confused",
    "i'm scared",
    "help me",
    "i can't remember",
    "what's happening",
    "i don't understand",
]


# ----------------------------
# Data Classes
# ----------------------------
@dataclass
class VoiceRecording:
    """Family voice recording metadata."""
    id: str
    person_name: str  # Family member who recorded
    message_type: str  # "reassurance", "greeting", "reminder", "custom"
    file_path: str
    duration_seconds: float
    recorded_at: float
    text_content: Optional[str] = None  # Transcription if available


@dataclass
class EmotionalState:
    """Current emotional state of the patient."""
    stress_level: float = 0.0  # 0.0 = calm, 1.0 = highly stressed
    recent_phrases: List[Tuple[str, float]] = field(default_factory=list)  # (phrase, timestamp)
    last_comfort_time: float = 0.0
    stress_triggers: List[str] = field(default_factory=list)  # Recently detected triggers


# ----------------------------
# Voice Recording Manager
# ----------------------------
class VoiceRecordingManager:
    """Manages family voice recordings for emotional comfort."""

    def __init__(self):
        self.db_dir = VOICE_DB_DIR
        self.meta_path = VOICE_META_PATH
        self._ensure_db()
        self.recordings = self._load_recordings()

    def _ensure_db(self):
        """Create voice recording database if it doesn't exist."""
        os.makedirs(self.db_dir, exist_ok=True)
        if not os.path.exists(self.meta_path):
            with open(self.meta_path, "w") as f:
                json.dump({}, f, indent=2)

    def _load_recordings(self) -> Dict[str, VoiceRecording]:
        """Load voice recordings metadata."""
        with open(self.meta_path, "r") as f:
            data = json.load(f)

        recordings = {}
        for rec_id, rec_data in data.items():
            recordings[rec_id] = VoiceRecording(
                id=rec_id,
                person_name=rec_data["person_name"],
                message_type=rec_data["message_type"],
                file_path=rec_data["file_path"],
                duration_seconds=rec_data["duration_seconds"],
                recorded_at=rec_data["recorded_at"],
                text_content=rec_data.get("text_content"),
            )

        return recordings

    def _save_recordings(self):
        """Save voice recordings metadata."""
        data = {}
        for rec_id, recording in self.recordings.items():
            data[rec_id] = {
                "person_name": recording.person_name,
                "message_type": recording.message_type,
                "file_path": recording.file_path,
                "duration_seconds": recording.duration_seconds,
                "recorded_at": recording.recorded_at,
                "text_content": recording.text_content,
            }

        with open(self.meta_path, "w") as f:
            json.dump(data, f, indent=2)

    def add_recording(
        self,
        person_name: str,
        message_type: str,
        file_path: str,
        duration_seconds: float,
        text_content: Optional[str] = None,
    ) -> str:
        """Add a new voice recording."""
        rec_id = f"voice_{int(time.time())}_{len(self.recordings)}"

        recording = VoiceRecording(
            id=rec_id,
            person_name=person_name,
            message_type=message_type,
            file_path=file_path,
            duration_seconds=duration_seconds,
            recorded_at=time.time(),
            text_content=text_content,
        )

        self.recordings[rec_id] = recording
        self._save_recordings()

        return rec_id

    def get_recording(self, rec_id: str) -> Optional[VoiceRecording]:
        """Get a specific recording."""
        return self.recordings.get(rec_id)

    def get_recordings_by_type(self, message_type: str) -> List[VoiceRecording]:
        """Get all recordings of a specific type."""
        return [
            rec for rec in self.recordings.values()
            if rec.message_type == message_type
        ]

    def get_all_recordings(self) -> List[VoiceRecording]:
        """Get all recordings."""
        return list(self.recordings.values())

    def delete_recording(self, rec_id: str):
        """Delete a recording."""
        if rec_id in self.recordings:
            recording = self.recordings[rec_id]

            # Delete audio file if it exists
            if os.path.exists(recording.file_path):
                os.remove(recording.file_path)

            del self.recordings[rec_id]
            self._save_recordings()


# ----------------------------
# Stress Detection
# ----------------------------
class StressDetector:
    """Detects stress signals from repeated phrases."""

    def __init__(self):
        self.phrase_history: List[Tuple[str, float]] = []  # (phrase, timestamp)
        self.last_stress_detection = 0.0

    def normalize_phrase(self, phrase: str) -> str:
        """Normalize phrase for comparison."""
        return phrase.lower().strip()

    def is_anxious_phrase(self, phrase: str) -> bool:
        """Check if phrase indicates anxiety."""
        normalized = self.normalize_phrase(phrase)
        return any(anxious in normalized for anxious in ANXIOUS_PHRASES)

    def add_phrase(self, phrase: str, timestamp: Optional[float] = None):
        """Add a phrase to history."""
        if timestamp is None:
            timestamp = time.time()

        normalized = self.normalize_phrase(phrase)
        self.phrase_history.append((normalized, timestamp))

        # Clean old phrases outside window
        cutoff = timestamp - PHRASE_WINDOW_SECONDS
        self.phrase_history = [
            (p, t) for p, t in self.phrase_history if t > cutoff
        ]

    def detect_stress(self) -> Tuple[bool, Optional[str]]:
        """
        Detect if user is stressed based on repeated phrases.

        Returns:
            (is_stressed, trigger_phrase)
        """
        now = time.time()

        # Cooldown period - don't detect again too soon
        if now - self.last_stress_detection < STRESS_COOLDOWN_SECONDS:
            return False, None

        # Count phrase repetitions
        phrase_counts = defaultdict(int)
        for phrase, _ in self.phrase_history:
            phrase_counts[phrase] += 1

        # Check for repeated anxious phrases
        for phrase, count in phrase_counts.items():
            if count >= PHRASE_REPEAT_THRESHOLD and self.is_anxious_phrase(phrase):
                self.last_stress_detection = now
                return True, phrase

        return False, None

    def get_stress_level(self) -> float:
        """
        Get current stress level (0.0 - 1.0).

        Based on:
        - Number of anxious phrases
        - Repetition frequency
        - Recency
        """
        now = time.time()
        recent_cutoff = now - 60  # Last minute

        # Count recent anxious phrases
        recent_anxious = sum(
            1 for phrase, timestamp in self.phrase_history
            if timestamp > recent_cutoff and self.is_anxious_phrase(phrase)
        )

        # Normalize to 0-1 scale (5+ recent anxious phrases = max stress)
        stress_level = min(recent_anxious / 5.0, 1.0)

        return stress_level


# ----------------------------
# Emotional Comfort Module
# ----------------------------
class EmotionalComfortModule:
    """
    Handles Scenario 5: Emotional Comfort

    Detects stress and provides calming responses.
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

        self.voice_manager = VoiceRecordingManager()
        self.stress_detector = StressDetector()
        self.emotional_state = EmotionalState()

    def process_speech(self, text: str):
        """Process spoken text for stress detection."""
        self.stress_detector.add_phrase(text)
        self.emotional_state.recent_phrases.append((text, time.time()))

        # Keep only recent phrases
        cutoff = time.time() - PHRASE_WINDOW_SECONDS
        self.emotional_state.recent_phrases = [
            (phrase, t) for phrase, t in self.emotional_state.recent_phrases
            if t > cutoff
        ]

    def check_stress(self) -> Tuple[bool, Optional[str]]:
        """Check if user is currently stressed."""
        return self.stress_detector.detect_stress()

    def get_comfort_response(
        self,
        stress_trigger: Optional[str] = None,
        prefer_voice: bool = True,
    ) -> Tuple[str, Optional[str]]:
        """
        Generate comforting response.

        Returns:
            (text_message, voice_file_path)
        """
        # Try to use family voice recording first
        if prefer_voice:
            voice_path = self._get_appropriate_voice_recording(stress_trigger)
            if voice_path:
                text = self._generate_text_for_voice(stress_trigger)
                return text, voice_path

        # Generate text comfort message
        text = self._generate_comfort_text(stress_trigger)
        return text, None

    def _get_appropriate_voice_recording(
        self,
        stress_trigger: Optional[str]
    ) -> Optional[str]:
        """Get an appropriate family voice recording."""
        # Get reassurance recordings
        reassurance_recs = self.voice_manager.get_recordings_by_type("reassurance")

        if not reassurance_recs:
            return None

        # Pick a random one for variety
        recording = random.choice(reassurance_recs)

        # Check if file exists
        if os.path.exists(recording.file_path):
            return recording.file_path

        return None

    def _generate_text_for_voice(self, stress_trigger: Optional[str]) -> str:
        """Generate text to display with voice playback."""
        if stress_trigger:
            return f"Let me help you feel better. Playing a message from your family."
        return "Here's a message from your family."

    def _generate_comfort_text(self, stress_trigger: Optional[str]) -> str:
        """Generate comforting text message."""
        if self.use_llm and self.llm_manager:
            return self._generate_llm_comfort(stress_trigger)
        else:
            return self._generate_template_comfort(stress_trigger)

    def _generate_template_comfort(self, stress_trigger: Optional[str]) -> str:
        """Template-based comfort message."""
        messages = [
            "You're safe here. Everything is okay.",
            "You're at home with people who care about you.",
            "Take a deep breath. You're in a safe place.",
            "It's okay to feel confused. You're not alone.",
            "Your family loves you. You're safe and cared for.",
        ]

        # Add trigger-specific messages
        if stress_trigger:
            if "where" in stress_trigger.lower():
                return "You're at home. This is your safe place. Everything is okay."
            elif "who" in stress_trigger.lower():
                return "You're with people who care about you. You're safe here."
            elif "lost" in stress_trigger.lower() or "scared" in stress_trigger.lower():
                return "You're not lost. You're safe at home. Take a deep breath."

        return random.choice(messages)

    def _generate_llm_comfort(self, stress_trigger: Optional[str]) -> str:
        """LLM-based comfort message."""
        system = (
            "You are providing emotional comfort to someone with memory impairment "
            "who is experiencing anxiety or stress. Be extremely calming, reassuring, "
            "and grounding. Keep it very brief (1-2 sentences). Focus on safety and reassurance."
        )

        prompt = f"""
        The person is showing signs of stress or anxiety.
        {'They have been repeating: "' + stress_trigger + '"' if stress_trigger else ''}

        Provide a brief, calming, reassuring message that helps them feel safe and grounded.
        """

        try:
            return self.llm_manager.generate(prompt, system)
        except:
            return self._generate_template_comfort(stress_trigger)

    def get_stress_level(self) -> float:
        """Get current stress level (0.0 - 1.0)."""
        return self.stress_detector.get_stress_level()


# ----------------------------
# CLI Testing
# ----------------------------
def main():
    """Test the emotional comfort module."""
    print("\n" + "="*60)
    print("Emotional Comfort Module - Test")
    print("="*60 + "\n")

    module = EmotionalComfortModule(use_llm=False)

    # Test stress detection
    print("Testing stress detection...\n")

    test_phrases = [
        "Where am I?",
        "I don't know where I am",
        "Where am I?",  # Repeat
        "Who are you?",
        "Where am I?",  # Third time - should trigger
    ]

    for i, phrase in enumerate(test_phrases, 1):
        print(f"{i}. User says: '{phrase}'")
        module.process_speech(phrase)

        is_stressed, trigger = module.check_stress()
        stress_level = module.get_stress_level()

        print(f"   Stress level: {stress_level:.2f}")

        if is_stressed:
            print(f"   ⚠️  STRESS DETECTED! Trigger: '{trigger}'")
            text, voice_path = module.get_comfort_response(
                stress_trigger=trigger,
                prefer_voice=False  # No voice recordings yet
            )
            print(f"   Comfort response: '{text}'")
            print()

        time.sleep(0.1)  # Small delay between phrases

    # Test voice recording management
    print("\n" + "-"*60)
    print("Voice Recording Manager")
    print("-"*60 + "\n")

    recordings = module.voice_manager.get_all_recordings()
    print(f"Total recordings: {len(recordings)}")

    if recordings:
        for rec in recordings:
            print(f"- {rec.person_name}: {rec.message_type} ({rec.duration_seconds}s)")
    else:
        print("No voice recordings yet.")
        print("\nTo add recordings, use the caregiver UI:")
        print("  python caregiver_ui.py")
        print("  Navigate to: http://localhost:8000/voices")

    print()


if __name__ == "__main__":
    main()
