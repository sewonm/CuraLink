"""
LLM module with multiple backend support.

Supports:
- OpenAI (cloud, best quality, requires API key)
- Ollama (local, Llama/Mistral/etc, free)
- Anthropic Claude (cloud, alternative)
"""

import os
import json
import logging
from abc import ABC, abstractmethod
from enum import Enum
from typing import Optional, Dict, Any, List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMBackend(str, Enum):
    OPENAI = "openai"
    OLLAMA = "ollama"
    ANTHROPIC = "anthropic"


class LLMProvider(ABC):
    """Abstract LLM provider."""

    @abstractmethod
    def generate(self, prompt: str, system: Optional[str] = None, **kwargs) -> str:
        """
        Generate text from prompt.

        Args:
            prompt: User prompt
            system: Optional system message
            **kwargs: Provider-specific options

        Returns:
            Generated text
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this LLM backend is available."""
        pass


class OpenAILLM(LLMProvider):
    """OpenAI LLM provider."""

    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model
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

    def generate(self, prompt: str, system: Optional[str] = None, **kwargs) -> str:
        client = self._get_client()

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}")
            raise

    def is_available(self) -> bool:
        try:
            self._get_client()
            return True
        except:
            return False


class OllamaLLM(LLMProvider):
    """
    Ollama LLM provider (local).

    Requires Ollama installed: https://ollama.ai
    """

    def __init__(self, model: str = "llama3.2:3b", base_url: str = "http://localhost:11434"):
        """
        Initialize Ollama LLM.

        Recommended models for Alzheimer's care (speed vs quality):
        - llama3.2:1b (fastest, basic)
        - llama3.2:3b (good balance)
        - llama3.1:8b (best quality, slower)
        - mistral:7b (alternative, fast)
        """
        self.model = model
        self.base_url = base_url

    def generate(self, prompt: str, system: Optional[str] = None, **kwargs) -> str:
        import requests

        url = f"{self.base_url}/api/generate"

        # Build full prompt with system message
        full_prompt = prompt
        if system:
            full_prompt = f"<|system|>\n{system}\n<|user|>\n{prompt}\n<|assistant|>\n"

        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False,
            "options": kwargs
        }

        try:
            response = requests.post(url, json=payload, timeout=60)
            response.raise_for_status()
            return response.json()["response"].strip()
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama generation failed: {e}")
            raise

    def is_available(self) -> bool:
        import requests
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                # Check if any models are available
                data = response.json()
                models = data.get("models", [])
                return len(models) > 0
            return False
        except:
            return False

    def list_models(self) -> List[str]:
        """List available Ollama models."""
        import requests
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            data = response.json()
            return [model["name"] for model in data.get("models", [])]
        except:
            return []


class AnthropicLLM(LLMProvider):
    """Anthropic Claude provider (alternative cloud option)."""

    def __init__(self, model: str = "claude-3-haiku-20240307"):
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import anthropic
                self._client = anthropic.Anthropic()
            except Exception as e:
                logger.error(f"Failed to initialize Anthropic client: {e}")
                raise
        return self._client

    def generate(self, prompt: str, system: Optional[str] = None, **kwargs) -> str:
        client = self._get_client()

        try:
            response = client.messages.create(
                model=self.model,
                max_tokens=kwargs.get("max_tokens", 1024),
                system=system or "",
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except Exception as e:
            logger.error(f"Anthropic generation failed: {e}")
            raise

    def is_available(self) -> bool:
        try:
            self._get_client()
            return True
        except:
            return False


class LLMManager:
    """
    LLM manager that automatically selects best available backend.

    Priority order (local-first):
    1. Ollama (local, free, privacy-preserving)
    2. OpenAI (cloud, best quality)
    3. Anthropic (cloud, alternative)
    """

    def __init__(self, preferred_backend: Optional[LLMBackend] = None):
        self.preferred_backend = preferred_backend
        self.providers = {
            LLMBackend.OPENAI: OpenAILLM(),
            LLMBackend.OLLAMA: OllamaLLM(),
            LLMBackend.ANTHROPIC: AnthropicLLM(),
        }
        self._active_provider = None

    def _select_provider(self) -> LLMProvider:
        """Auto-select best available LLM provider."""
        if self._active_provider:
            return self._active_provider

        # Try preferred backend first
        if self.preferred_backend:
            provider = self.providers[self.preferred_backend]
            if provider.is_available():
                logger.info(f"Using preferred LLM backend: {self.preferred_backend}")
                self._active_provider = provider
                return provider

        # Try in priority order (local-first)
        priority_order = [
            LLMBackend.OLLAMA,    # Local first
            LLMBackend.OPENAI,    # Cloud fallback
            LLMBackend.ANTHROPIC, # Alternative cloud
        ]

        for backend in priority_order:
            provider = self.providers[backend]
            if provider.is_available():
                logger.info(f"Auto-selected LLM backend: {backend}")
                self._active_provider = provider
                return provider

        raise RuntimeError("No LLM backend available")

    def generate(self, prompt: str, system: Optional[str] = None, **kwargs) -> str:
        """
        Generate text from prompt.

        Args:
            prompt: User prompt
            system: Optional system message
            **kwargs: Provider-specific options

        Returns:
            Generated text
        """
        provider = self._select_provider()
        return provider.generate(prompt, system, **kwargs)

    def get_active_backend(self) -> Optional[LLMBackend]:
        """Get currently active LLM backend."""
        if self._active_provider:
            for backend, provider in self.providers.items():
                if provider is self._active_provider:
                    return backend
        return None


# =============================================================================
# High-level functions for Alzheimer's care scenarios
# =============================================================================

def generate_scene_narration(
    people: List[Dict[str, Any]],
    objects: List[Dict[str, Any]],
    place: str = "unknown",
    time_of_day: str = "daytime",
    llm_manager: Optional[LLMManager] = None
) -> str:
    """
    Generate context-aware narration for Scenario 1.

    Example output:
    "You're in your living room. There's a couch in front of you,
    a window to your left, and it's daytime. You're safe."
    """
    if llm_manager is None:
        llm_manager = LLMManager()

    system = (
        "You are a calm, reassuring companion for someone with memory impairment. "
        "Be concise (1-3 sentences), focus on orientation (place, time), "
        "and always end with reassurance like 'You're safe.'"
    )

    # Build scene description
    people_text = ""
    if people:
        names = [p.get("name", "someone") for p in people]
        relationships = [p.get("relationship", "") for p in people]
        people_text = f"People present: {', '.join([f'{n} ({r})' for n, r in zip(names, relationships)])}\n"

    objects_text = ""
    if objects:
        obj_labels = [o.get("label", "") for o in objects[:5]]  # Top 5 objects
        objects_text = f"Notable objects: {', '.join(obj_labels)}\n"

    prompt = (
        f"Generate a brief, reassuring description of the environment:\n\n"
        f"Location: {place}\n"
        f"Time: {time_of_day}\n"
        f"{people_text}"
        f"{objects_text}\n"
        f"Focus on orientation (where, when) and reassurance."
    )

    return llm_manager.generate(prompt, system)


def generate_face_recognition_response(
    name: str,
    relationship: str,
    context: Optional[str] = None,
    llm_manager: Optional[LLMManager] = None
) -> str:
    """
    Generate natural face recognition response for Scenario 2.

    Example output:
    "This is Sarah, your granddaughter. She usually visits you in the afternoons."
    """
    if llm_manager is None:
        llm_manager = LLMManager()

    system = (
        "You are helping someone with memory impairment recognize people. "
        "Be warm, brief (1-2 sentences), and include helpful context."
    )

    prompt = (
        f"Someone asks 'Who is this?' about a person.\n\n"
        f"Name: {name}\n"
        f"Relationship: {relationship}\n"
    )

    if context:
        prompt += f"Context: {context}\n"

    prompt += "\nProvide a warm, brief introduction."

    return llm_manager.generate(prompt, system)


def extract_routine_from_conversation(
    conversation_text: str,
    llm_manager: Optional[LLMManager] = None
) -> Optional[Dict[str, str]]:
    """
    Extract potential routine from conversation for Scenario 3.

    Example input:
    "Don't forget, you water the plants every morning."

    Example output:
    {
        "task": "Water plants",
        "frequency": "daily",
        "time_of_day": "morning",
        "original_text": "water the plants every morning"
    }
    """
    if llm_manager is None:
        llm_manager = LLMManager()

    system = (
        "You are extracting routine reminders from conversations. "
        "Return ONLY valid JSON with keys: task, frequency, time_of_day, original_text. "
        "If no routine is detected, return empty JSON {}."
    )

    prompt = (
        f"Extract any routine/reminder from this conversation:\n\n"
        f'"{conversation_text}"\n\n'
        f"Return JSON with: task, frequency (daily/weekly/monthly), "
        f"time_of_day (morning/afternoon/evening/night or specific time), original_text"
    )

    response = llm_manager.generate(prompt, system)

    try:
        # Try to parse JSON from response
        # Handle cases where LLM wraps JSON in markdown code blocks
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0].strip()
        elif "```" in response:
            response = response.split("```")[1].split("```")[0].strip()

        result = json.loads(response)

        # Validate required fields
        if result and "task" in result and "frequency" in result:
            return result
        return None

    except json.JSONDecodeError:
        logger.warning(f"Failed to parse routine JSON: {response}")
        return None


def generate_routine_reminder(
    task: str,
    time_of_day: str,
    gentle: bool = True,
    llm_manager: Optional[LLMManager] = None
) -> str:
    """
    Generate gentle routine reminder for Scenario 3.

    Example output:
    "Good morning. It's time to water your plants."
    """
    if llm_manager is None:
        llm_manager = LLMManager()

    system = (
        "You are gently reminding someone with memory impairment about a routine task. "
        "Be non-alarming, brief (1 sentence), and use 'It's time to...' phrasing."
    )

    greeting = {
        "morning": "Good morning",
        "afternoon": "Good afternoon",
        "evening": "Good evening",
        "night": "It's evening"
    }.get(time_of_day.lower(), "Hello")

    prompt = (
        f"Generate a gentle reminder:\n"
        f"Time: {time_of_day}\n"
        f"Task: {task}\n"
        f"Start with: '{greeting}'"
    )

    return llm_manager.generate(prompt, system)


def test_llm_backends():
    """Test all available LLM backends."""
    print("\n" + "="*60)
    print("LLM Backend Availability Test")
    print("="*60 + "\n")

    manager = LLMManager()

    for backend in LLMBackend:
        provider = manager.providers[backend]
        available = provider.is_available()

        status = "✓ Available" if available else "✗ Not available"
        print(f"{backend.value:12s} : {status}")

        if available and backend == LLMBackend.OLLAMA:
            # Show available Ollama models
            models = provider.list_models()
            if models:
                print(f"  Models: {', '.join(models[:3])}")

    print("\n" + "="*60)
    print("Auto-selected backend:")
    active_backend = manager.get_active_backend()
    if active_backend:
        print(f"  {active_backend}")
    else:
        print("  None (no backends available)")
    print("="*60 + "\n")

    # Test generation only if backend available
    if active_backend:
        print("Testing generation...\n")
        test_prompt = "Say hello in a friendly, brief way."
        try:
            response = manager.generate(test_prompt)
            print(f"Response: {response}")
        except Exception as e:
            print(f"Generation failed: {e}")
        print("\n")
    else:
        print("⚠️  No LLM backends available.")
        print("Install one of:")
        print("  • Ollama: curl -fsSL https://ollama.ai/install.sh | sh")
        print("  • OpenAI: pip install openai (+ set OPENAI_API_KEY)")
        print("\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test LLM backends")
    parser.add_argument("--test", action="store_true", help="Test all backends")
    parser.add_argument("--backend", type=str, choices=["openai", "ollama", "anthropic"],
                        help="Use specific backend")
    parser.add_argument("--prompt", type=str, default="Hello, how are you?",
                        help="Test prompt")
    parser.add_argument("--scenario", type=str,
                        choices=["narration", "recognition", "routine_extract", "routine_remind"],
                        help="Test specific scenario")

    args = parser.parse_args()

    if args.test:
        test_llm_backends()
    elif args.scenario:
        manager = LLMManager(preferred_backend=LLMBackend(args.backend) if args.backend else None)

        if args.scenario == "narration":
            result = generate_scene_narration(
                people=[{"name": "Sarah", "relationship": "granddaughter"}],
                objects=[{"label": "couch"}, {"label": "window"}],
                place="living room",
                time_of_day="daytime",
                llm_manager=manager
            )
            print(f"\nNarration: {result}\n")

        elif args.scenario == "recognition":
            result = generate_face_recognition_response(
                "Sarah",
                "granddaughter",
                "Usually visits in the afternoons",
                llm_manager=manager
            )
            print(f"\nRecognition: {result}\n")

        elif args.scenario == "routine_extract":
            result = extract_routine_from_conversation(
                "Don't forget, you water the plants every morning.",
                llm_manager=manager
            )
            print(f"\nExtracted routine: {json.dumps(result, indent=2)}\n")

        elif args.scenario == "routine_remind":
            result = generate_routine_reminder(
                "water your plants",
                "morning",
                llm_manager=manager
            )
            print(f"\nReminder: {result}\n")

    else:
        # Default: auto-select and generate
        backend = LLMBackend(args.backend) if args.backend else None
        manager = LLMManager(preferred_backend=backend)
        response = manager.generate(args.prompt)
        print(f"\nUsing backend: {manager.get_active_backend()}")
        print(f"Response: {response}\n")
