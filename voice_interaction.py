"""
Voice Interaction Module

Provides:
- Speech-to-text for commands
- Intent classification for scenarios
- Continuous listening for routine detection
"""

import os
import time
import threading
import queue
from typing import Optional, Tuple, Callable
from dataclasses import dataclass
from collections import deque
import re


# Try to import speech recognition libraries
try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False
    print("⚠️  speech_recognition not installed. Install with: pip install SpeechRecognition pyaudio")


# ----------------------------
# Configuration
# ----------------------------
WAKE_WORD = "kira"
WAKE_WORD_TIMEOUT = 15.0  # CHANGED: was 10.0 (listen longer for command after wake word)

# CHANGED/ADDED: Listening window controls
LISTEN_TIMEOUT = 8            # How long to wait for speech to start (was 5)
PHRASE_TIME_LIMIT = 30       # Max length of captured phrase in continuous loop (was 5)
COMMAND_PHRASE_TIME_LIMIT = 20  # Max length after wake word when capturing command (was 10)

# Intent keywords for scenario detection
SCENARIO_INTENTS = {
    "environment": [
        "what am i looking at",
        "what's around me",
        "where am i",  # Can be either location or environment
        "what do i see",
        "describe",
        "tell me what",
    ],
    "face_recognition": [
        "who is this",
        "who is that",
        "who are they",
        "do i know them",
        "who's here",
        "recognize",
    ],
    "location": [
        "where am i",
        "where is this",
        "what place",
        "am i home",
        "where's home",
    ],
    "comfort": [
        "i'm scared",
        "i'm confused",
        "i'm lost",
        "help me",
        "i don't understand",
        "i don't know",
        "i can't remember",
    ],
}

# Routine-related phrases (passive listening)
ROUTINE_KEYWORDS = [
    "i need to",
    "i have to",
    "i should",
    "remind me",
    "don't forget",
    "remember to",
    "at {time}",
    "in the morning",
    "in the evening",
    "every day",
    "every morning",
]


# ----------------------------
# Data Classes
# ----------------------------
@dataclass
class VoiceCommand:
    """Parsed voice command."""
    text: str
    intent: Optional[str] = None  # "environment", "face_recognition", "location", "comfort"
    confidence: float = 0.0


@dataclass
class ConversationSnippet:
    """Snippet of conversation for routine detection."""
    text: str
    timestamp: float


# ----------------------------
# Intent Classifier
# ----------------------------
class IntentClassifier:
    """Classifies voice commands into scenario intents."""

    def classify(self, text: str) -> Tuple[Optional[str], float]:
        """
        Classify intent from text.

        Returns:
            (intent, confidence)
        """
        text_lower = text.lower().strip()

        # Check each scenario's keywords
        best_intent = None
        best_score = 0.0

        for intent, keywords in SCENARIO_INTENTS.items():
            score = 0.0
            for keyword in keywords:
                if keyword in text_lower:
                    score += 1.0

            # Normalize by number of keywords
            score = score / len(keywords)

            if score > best_score:
                best_score = score
                best_intent = intent

        # Require minimum confidence
        if best_score < 0.1:
            return None, 0.0

        # Disambiguate "where am i" based on context
        if best_intent == "environment" and "where am i" in text_lower:
            # If mentions fear/confusion, it's more about orientation
            if any(word in text_lower for word in ["scared", "confused", "lost"]):
                best_intent = "location"

        return best_intent, best_score


# ----------------------------
# Routine Detector
# ----------------------------
class RoutineDetector:
    """Detects potential routines from conversation."""

    def __init__(self, window_size: int = 50):
        self.conversation_history = deque(maxlen=window_size)

        # NEW: prevent repeated firing on the same snippet
        self._last_processed_ts = 0.0

    def add_snippet(self, text: str) -> ConversationSnippet:
        """Add conversation snippet and return it."""
        snippet = ConversationSnippet(
            text=text,
            timestamp=time.time()
        )
        self.conversation_history.append(snippet)
        return snippet

    def detect_routines_from_text(self, text: str) -> list:
        """
        Detect routines from a single utterance (prevents cross-snippet mixing).

        Returns:
            List of (routine_text, original_text) tuples
        """
        routines = []
        text_lower = text.lower().strip()

        for keyword in ROUTINE_KEYWORDS:
            if keyword in text_lower:
                # Extract context ONLY within this text
                pattern = f".{{0,50}}{re.escape(keyword)}.{{0,50}}"
                matches = re.finditer(pattern, text_lower, re.IGNORECASE)

                for match in matches:
                    context = match.group(0).strip()
                    if len(context) > 15:
                        routines.append((context, text))  # original_text is THIS utterance only

        return routines

    def detect_routines(self) -> list:
        """
        Backward compatible method: detects routines only on the most recent snippet.
        """
        if not self.conversation_history:
            return []

        latest = self.conversation_history[-1]

        # Avoid reprocessing the same snippet repeatedly
        if latest.timestamp <= self._last_processed_ts:
            return []

        self._last_processed_ts = latest.timestamp
        return self.detect_routines_from_text(latest.text)


# ----------------------------
# Voice Listener
# ----------------------------
class VoiceListener:
    """
    Listens for voice commands with wake word detection.

    Two modes:
    1. Wake word mode: Listen for "cura" then capture command
    2. Continuous mode: Always listening for routine detection
    """

    def __init__(
        self,
        wake_word: str = WAKE_WORD,
        on_command: Optional[Callable[[VoiceCommand], None]] = None,
        on_routine_detected: Optional[Callable[[str, str], None]] = None,
    ):
        if not SPEECH_RECOGNITION_AVAILABLE:
            raise RuntimeError("speech_recognition library not available")

        self.wake_word = wake_word.lower()
        self.on_command = on_command
        self.on_routine_detected = on_routine_detected

        self.recognizer = sr.Recognizer()

        # Adjust recognizer settings for better sensitivity
        self.recognizer.energy_threshold = 300  # Lower = more sensitive
        self.recognizer.dynamic_energy_threshold = True
        # CHANGED: tolerate longer pauses mid-sentence before ending phrase
        self.recognizer.pause_threshold = 1.2  # was 0.8

        print("🔍 DEBUG: Initializing microphone...")
        self.microphone = sr.Microphone()
        print(f"🔍 DEBUG: Microphone initialized: {self.microphone}")

        # Adjust for ambient noise
        print("Calibrating for ambient noise... (speak nothing for 2 seconds)")
        with self.microphone as source:
            print(f"🔍 DEBUG: Ambient noise level before calibration: {self.recognizer.energy_threshold}")
            self.recognizer.adjust_for_ambient_noise(source, duration=2)
            print(f"🔍 DEBUG: Ambient noise level after calibration: {self.recognizer.energy_threshold}")
            print("Ready!")

        self.classifier = IntentClassifier()
        self.routine_detector = RoutineDetector()

        self.listening = False
        self.listen_thread = None
        self.command_queue = queue.Queue()

        # Continuous listening for routines
        self.continuous_listening = True

    def start(self):
        """Start listening for wake word and routines."""
        self.listening = True
        self.listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.listen_thread.start()

    def stop(self):
        """Stop listening."""
        self.listening = False
        if self.listen_thread:
            self.listen_thread.join(timeout=2)

    def _listen_loop(self):
        """Main listening loop."""
        print(f"\nListening for wake word '{self.wake_word}'...")
        print("(Continuous listening active for routine detection)\n")
        print("🔍 DEBUG: Starting listen loop")

        listen_count = 0
        speech_detected_count = 0
        wake_word_count = 0

        while self.listening:
            try:
                listen_count += 1
                if listen_count % 10 == 0:
                    print(f"🔍 DEBUG: Still listening... ({listen_count} cycles, {speech_detected_count} speech detected, {wake_word_count} wake words)")

                with self.microphone as source:
                    # Listen for audio (continuous loop)
                    if listen_count == 1 or listen_count % 10 == 0:
                        print(f"🎤 DEBUG: Listening for audio... (energy threshold: {self.recognizer.energy_threshold:.0f})")
                    # CHANGED: increased timeout + phrase_time_limit
                    audio = self.recognizer.listen(
                        source,
                        timeout=LISTEN_TIMEOUT,
                        phrase_time_limit=PHRASE_TIME_LIMIT
                    )
                    print(f"🎤 DEBUG: Audio captured! Size: {len(audio.frame_data)} bytes, sending to recognition...")

                # Recognize speech
                try:
                    print("🔄 DEBUG: Calling Google Speech Recognition API...")
                    text = self.recognizer.recognize_google(audio).lower()
                    speech_detected_count += 1
                    print(f"✅ DEBUG: Recognized text: '{text}'")

                    # Add to routine detector (continuous)
                    if self.continuous_listening:
                        snippet = self.routine_detector.add_snippet(text)
                        routines = self.routine_detector.detect_routines_from_text(snippet.text)

                        if routines and self.on_routine_detected:
                            for routine_text, original in routines:
                                print(f"📋 DEBUG: Routine detected in continuous listening")
                                self.on_routine_detected(routine_text, original)

                    # Check for wake word
                    print(f"🔍 DEBUG: Checking for wake word '{self.wake_word}' in '{text}'")
                    if self.wake_word in text:
                        wake_word_count += 1
                        print(f"\n✓ Wake word detected: '{self.wake_word}' (count: {wake_word_count})")

                        # Extract command after wake word
                        wake_idx = text.find(self.wake_word)
                        command_text = text[wake_idx + len(self.wake_word):].strip()
                        print(f"🔍 DEBUG: Command text after wake word: '{command_text}'")

                        # If no command after wake word, listen again (FIXED: reopen mic source)
                        if not command_text:
                            print("Listening for command...")
                            print("🎤 DEBUG: No command after wake word, listening again...")
                            with self.microphone as source2:
                                command_audio = self.recognizer.listen(
                                    source2,
                                    timeout=WAKE_WORD_TIMEOUT,
                                    phrase_time_limit=COMMAND_PHRASE_TIME_LIMIT
                                )
                            print("🔄 DEBUG: Recognizing command...")
                            command_text = self.recognizer.recognize_google(command_audio)
                            print(f"✅ DEBUG: Command recognized: '{command_text}'")

                        print(f"Command: '{command_text}'")

                        # Classify intent
                        print(f"🔍 DEBUG: Classifying intent for: '{command_text}'")
                        intent, confidence = self.classifier.classify(command_text)
                        print(f"🔍 DEBUG: Intent result: {intent}, confidence: {confidence:.2f}")

                        if intent:
                            print(f"Intent: {intent} (confidence: {confidence:.2f})")
                        else:
                            print(f"⚠️ DEBUG: No intent classified! Command may not match any keywords")

                        # Create command object
                        command = VoiceCommand(
                            text=command_text,
                            intent=intent,
                            confidence=confidence
                        )

                        # Callback
                        print(f"🔄 DEBUG: Calling command callback with intent: {intent}")
                        if self.on_command:
                            self.on_command(command)
                        else:
                            print(f"⚠️ DEBUG: No command callback registered!")

                        print()

                except sr.UnknownValueError:
                    # Speech not understood - silent failure for continuous listening
                    print("⚠️ DEBUG: Speech not understood (UnknownValueError)")
                    pass
                except sr.RequestError as e:
                    print(f"❌ Speech recognition error: {e}")
                    print(f"🔍 DEBUG: This usually means no internet or API issue")

            except sr.WaitTimeoutError:
                # Timeout waiting for speech - normal
                if listen_count % 10 == 0:
                    print("⏱️ DEBUG: Listen timeout (no speech detected) - this is normal, waiting for voice...")
                pass
            except Exception as e:
                print(f"❌ Listening error: {e}")
                print(f"🔍 DEBUG: Exception type: {type(e)}")
                import traceback
                traceback.print_exc()
                time.sleep(0.5)

    def get_command(self, timeout: Optional[float] = None) -> Optional[VoiceCommand]:
        """Get next command from queue (non-blocking API)."""
        try:
            return self.command_queue.get(timeout=timeout)
        except queue.Empty:
            return None


# ----------------------------
# Voice Interaction Manager
# ----------------------------
class VoiceInteractionManager:
    """
    High-level voice interaction manager.

    Integrates:
    - Wake word detection
    - Intent classification
    - Routine detection
    - Callbacks for each scenario
    """

    def __init__(
        self,
        on_environment: Optional[Callable[[], None]] = None,
        on_face_recognition: Optional[Callable[[], None]] = None,
        on_location: Optional[Callable[[], None]] = None,
        on_comfort: Optional[Callable[[], None]] = None,
        on_routine_detected: Optional[Callable[[str], None]] = None,
    ):
        self.on_environment = on_environment
        self.on_face_recognition = on_face_recognition
        self.on_location = on_location
        self.on_comfort = on_comfort
        self.on_routine_detected = on_routine_detected

        self.listener = None
        self.emotional_comfort_module = None

    def start(self):
        """Start voice interaction."""
        if not SPEECH_RECOGNITION_AVAILABLE:
            print("⚠️  Speech recognition not available. Install with:")
            print("    pip install SpeechRecognition pyaudio")
            return False

        try:
            self.listener = VoiceListener(
                on_command=self._handle_command,
                on_routine_detected=self._handle_routine_detected,
            )
            self.listener.start()
            return True
        except Exception as e:
            print(f"Failed to start voice listener: {e}")
            return False

    def stop(self):
        """Stop voice interaction."""
        if self.listener:
            self.listener.stop()

    def set_emotional_comfort_module(self, module):
        """Set emotional comfort module for stress tracking."""
        self.emotional_comfort_module = module

    def _handle_command(self, command: VoiceCommand):
        """Handle voice command based on intent."""
        # Track for stress detection
        if self.emotional_comfort_module:
            self.emotional_comfort_module.process_speech(command.text)

        # Route to appropriate scenario
        if command.intent == "environment":
            if self.on_environment:
                self.on_environment()

        elif command.intent == "face_recognition":
            if self.on_face_recognition:
                self.on_face_recognition()

        elif command.intent == "location":
            if self.on_location:
                self.on_location()

        elif command.intent == "comfort":
            if self.on_comfort:
                self.on_comfort()

        elif command.intent is None:
            # Unknown intent - try to be helpful
            print("I'm not sure what you're asking. Try:")
            print("  - 'What am I looking at?'")
            print("  - 'Who is this?'")
            print("  - 'Where am I?'")

    def _handle_routine_detected(self, routine_text: str, original_text: str):
        """Handle detected routine from conversation."""
        print(f"\n📋 Possible routine detected: '{routine_text}'")

        if self.on_routine_detected:
            self.on_routine_detected(original_text)


# ----------------------------
# CLI Testing
# ----------------------------
def main():
    """Test voice interaction."""
    print("\n" + "="*60)
    print("Voice Interaction Module - Test")
    print("="*60 + "\n")

    if not SPEECH_RECOGNITION_AVAILABLE:
        print("❌ speech_recognition not installed")
        print("\nInstall with:")
        print("  pip install SpeechRecognition pyaudio")
        print("\nOn macOS, you may also need:")
        print("  brew install portaudio")
        return

    def on_command(command: VoiceCommand):
        print(f"\n✓ Command received: '{command.text}'")
        print(f"  Intent: {command.intent}")
        print(f"  Confidence: {command.confidence:.2f}\n")

    def on_routine(routine_text: str, original: str):
        print(f"\n📋 Routine detected!")
        print(f"  Text: '{routine_text}'")
        print(f"  From: '{original}'")
        print()

    try:
        listener = VoiceListener(
            on_command=on_command,
            on_routine_detected=on_routine,
        )

        print(f"Say '{WAKE_WORD}' followed by a command:")
        print("  - 'cura, what am I looking at?'")
        print("  - 'cura, who is this?'")
        print("  - 'cura, where am I?'")
        print("\nOr speak normally to detect routines:")
        print("  - 'I need to take my medicine at 8 AM'")
        print("  - 'Remind me to call Sarah every morning'")
        print("\nPress Ctrl+C to stop\n")

        listener.start()

        # Keep running
        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n\nStopping...")
            listener.stop()

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
