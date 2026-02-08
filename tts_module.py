"""
Text-to-Speech module with multiple backend support.

Supports:
- OpenAI TTS (cloud, fast, high quality)
- Coqui TTS (local, free, good quality)
- Piper TTS (local, very fast, good quality)
- System TTS (fallback, basic)
"""

import os
import logging
from abc import ABC, abstractmethod
from enum import Enum
from typing import Optional
import tempfile

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TTSBackend(str, Enum):
    OPENAI = "openai"
    COQUI = "coqui"
    PIPER = "piper"
    SYSTEM = "system"


class TTSProvider(ABC):
    """Abstract TTS provider."""

    @abstractmethod
    def speak(self, text: str, output_path: Optional[str] = None) -> str:
        """
        Convert text to speech.

        Args:
            text: Text to speak
            output_path: Optional output file path. If None, uses temp file.

        Returns:
            Path to generated audio file
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this TTS backend is available."""
        pass


class OpenAITTS(TTSProvider):
    """OpenAI TTS provider (cloud-based)."""

    def __init__(self, model: str = "tts-1", voice: str = "alloy"):
        self.model = model
        self.voice = voice
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import OpenAI
                self._client = OpenAI()
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
                raise
        return self._client

    def speak(self, text: str, output_path: Optional[str] = None) -> str:
        if output_path is None:
            output_path = tempfile.mktemp(suffix=".mp3", prefix="tts_")

        client = self._get_client()

        try:
            response = client.audio.speech.create(
                model=self.model,
                voice=self.voice,
                input=text
            )

            with open(output_path, "wb") as f:
                f.write(response.content)

            logger.info(f"OpenAI TTS: Generated speech at {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"OpenAI TTS failed: {e}")
            raise

    def is_available(self) -> bool:
        try:
            self._get_client()
            return True
        except:
            return False


class CoquiTTS(TTSProvider):
    """Coqui TTS provider (local, open-source)."""

    def __init__(self, model_name: str = "tts_models/en/ljspeech/tacotron2-DDC"):
        """
        Initialize Coqui TTS.

        Recommended models:
        - tts_models/en/ljspeech/tacotron2-DDC (good quality, slower)
        - tts_models/en/ljspeech/fast_pitch (faster)
        - tts_models/en/vctk/vits (multi-speaker, best quality)
        """
        self.model_name = model_name
        self._tts = None

    def _get_tts(self):
        if self._tts is None:
            try:
                from TTS.api import TTS
                logger.info(f"Loading Coqui TTS model: {self.model_name}")
                self._tts = TTS(model_name=self.model_name)
                logger.info("Coqui TTS model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load Coqui TTS: {e}")
                raise
        return self._tts

    def speak(self, text: str, output_path: Optional[str] = None) -> str:
        if output_path is None:
            output_path = tempfile.mktemp(suffix=".wav", prefix="tts_")

        tts = self._get_tts()

        try:
            tts.tts_to_file(text=text, file_path=output_path)
            logger.info(f"Coqui TTS: Generated speech at {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Coqui TTS failed: {e}")
            raise

    def is_available(self) -> bool:
        try:
            from TTS.api import TTS
            return True
        except ImportError:
            return False


class PiperTTS(TTSProvider):
    """Piper TTS provider (local, very fast)."""

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize Piper TTS.

        If model_path is None, uses default model.
        Download models from: https://github.com/rhasspy/piper/releases
        """
        self.model_path = model_path or self._find_default_model()

    def _find_default_model(self) -> Optional[str]:
        # Look for Piper models in common locations
        common_paths = [
            "/usr/share/piper/en_US-lessac-medium.onnx",
            "/opt/piper/models/en_US-lessac-medium.onnx",
            os.path.expanduser("~/piper/models/en_US-lessac-medium.onnx")
        ]
        for path in common_paths:
            if os.path.exists(path):
                return path
        return None

    def speak(self, text: str, output_path: Optional[str] = None) -> str:
        if output_path is None:
            output_path = tempfile.mktemp(suffix=".wav", prefix="tts_")

        if not self.model_path:
            raise RuntimeError(
                "Piper model not found. Download from: "
                "https://github.com/rhasspy/piper/releases"
            )

        try:
            import subprocess

            # Piper uses stdin for text and --output-file for audio
            cmd = ["piper", "--model", self.model_path, "--output-file", output_path]

            proc = subprocess.run(
                cmd,
                input=text.encode('utf-8'),
                capture_output=True,
                timeout=30
            )

            if proc.returncode != 0:
                raise RuntimeError(f"Piper failed: {proc.stderr.decode()}")

            logger.info(f"Piper TTS: Generated speech at {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Piper TTS failed: {e}")
            raise

    def is_available(self) -> bool:
        try:
            import subprocess
            result = subprocess.run(
                ["piper", "--version"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except:
            return False


class SystemTTS(TTSProvider):
    """System TTS provider (platform-specific fallback)."""

    def speak(self, text: str, output_path: Optional[str] = None) -> str:
        import platform
        import subprocess

        if output_path is None:
            output_path = tempfile.mktemp(suffix=".wav", prefix="tts_")

        system = platform.system()

        try:
            if system == "Darwin":  # macOS
                # Use 'say' command with output to file
                subprocess.run(
                    ["say", "-o", output_path, "--data-format=LEF32@22050", text],
                    check=True,
                    timeout=30
                )
            elif system == "Linux":
                # Use espeak
                subprocess.run(
                    ["espeak", "-w", output_path, text],
                    check=True,
                    timeout=30
                )
            elif system == "Windows":
                # Use PowerShell SAPI
                ps_script = f"""
                Add-Type -AssemblyName System.Speech
                $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
                $synth.SetOutputToWaveFile('{output_path}')
                $synth.Speak('{text}')
                $synth.Dispose()
                """
                subprocess.run(
                    ["powershell", "-Command", ps_script],
                    check=True,
                    timeout=30
                )
            else:
                raise RuntimeError(f"Unsupported platform: {system}")

            logger.info(f"System TTS: Generated speech at {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"System TTS failed: {e}")
            raise

    def is_available(self) -> bool:
        import platform
        import subprocess

        system = platform.system()
        try:
            if system == "Darwin":
                subprocess.run(["which", "say"], capture_output=True, check=True)
                return True
            elif system == "Linux":
                subprocess.run(["which", "espeak"], capture_output=True, check=True)
                return True
            elif system == "Windows":
                return True  # PowerShell SAPI is built-in
        except:
            return False


class TTSManager:
    """
    TTS manager that automatically selects best available backend.

    Priority order:
    1. Specified backend (if available)
    2. Coqui (local, best quality)
    3. Piper (local, fast)
    4. System TTS (fallback)
    5. OpenAI (cloud, requires API key)
    """

    def __init__(self, preferred_backend: Optional[TTSBackend] = None):
        self.preferred_backend = preferred_backend
        self.providers = {
            TTSBackend.OPENAI: OpenAITTS(),
            TTSBackend.COQUI: CoquiTTS(),
            TTSBackend.PIPER: PiperTTS(),
            TTSBackend.SYSTEM: SystemTTS(),
        }
        self._active_provider = None

    def _select_provider(self) -> TTSProvider:
        """Auto-select best available TTS provider."""
        if self._active_provider:
            return self._active_provider

        # Try preferred backend first
        if self.preferred_backend:
            provider = self.providers[self.preferred_backend]
            if provider.is_available():
                logger.info(f"Using preferred TTS backend: {self.preferred_backend}")
                self._active_provider = provider
                return provider

        # Try in priority order for local-first approach
        priority_order = [
            TTSBackend.COQUI,
            TTSBackend.PIPER,
            TTSBackend.SYSTEM,
            TTSBackend.OPENAI,  # Cloud as last resort
        ]

        for backend in priority_order:
            provider = self.providers[backend]
            if provider.is_available():
                logger.info(f"Auto-selected TTS backend: {backend}")
                self._active_provider = provider
                return provider

        raise RuntimeError("No TTS backend available")

    def speak(self, text: str, output_path: Optional[str] = None) -> str:
        """
        Generate speech from text.

        Args:
            text: Text to speak
            output_path: Optional output file path

        Returns:
            Path to generated audio file
        """
        provider = self._select_provider()
        return provider.speak(text, output_path)

    def get_active_backend(self) -> Optional[TTSBackend]:
        """Get currently active TTS backend."""
        if self._active_provider:
            for backend, provider in self.providers.items():
                if provider is self._active_provider:
                    return backend
        return None


def test_tts_backends():
    """Test all available TTS backends."""
    print("\n" + "="*60)
    print("TTS Backend Availability Test")
    print("="*60 + "\n")

    manager = TTSManager()

    test_text = "Hello, this is a test of the text to speech system."

    for backend in TTSBackend:
        provider = manager.providers[backend]
        available = provider.is_available()

        status = "✓ Available" if available else "✗ Not available"
        print(f"{backend.value:12s} : {status}")

        if available:
            try:
                print(f"  Testing {backend.value}...")
                output = provider.speak(test_text)
                print(f"  ✓ Generated: {output}")
            except Exception as e:
                print(f"  ✗ Failed: {e}")

    print("\n" + "="*60)
    print("Auto-selected backend:")
    selected = manager._select_provider()
    print(f"  {manager.get_active_backend()}")
    print("="*60 + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test TTS backends")
    parser.add_argument("--test", action="store_true", help="Test all backends")
    parser.add_argument("--backend", type=str, choices=["openai", "coqui", "piper", "system"],
                        help="Test specific backend")
    parser.add_argument("--text", type=str, default="Hello, this is a test.",
                        help="Text to speak")

    args = parser.parse_args()

    if args.test:
        test_tts_backends()
    elif args.backend:
        backend = TTSBackend(args.backend)
        manager = TTSManager(preferred_backend=backend)
        output = manager.speak(args.text)
        print(f"\nGenerated audio: {output}")
        print("Play with: mpv <file> or ffplay <file>")
    else:
        # Default: auto-select and speak
        manager = TTSManager()
        output = manager.speak(args.text)
        print(f"\nUsing backend: {manager.get_active_backend()}")
        print(f"Generated audio: {output}")
        print("Play with: mpv <file> or ffplay <file>")
