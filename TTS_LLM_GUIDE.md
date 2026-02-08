# TTS and LLM Setup Guide

This guide covers setting up **Text-to-Speech (TTS)** and **Local LLM** alternatives for privacy-first deployment.

## Overview

The system now supports multiple backends for both TTS and LLM:

### TTS Options (Text-to-Speech)

1. **OpenAI TTS** (cloud, fastest, best quality)
2. **Coqui TTS** (local, good quality, privacy-preserving) ✅ Recommended
3. **Piper TTS** (local, very fast, good quality)
4. **System TTS** (fallback, basic quality)

### LLM Options (Text Generation)

1. **Ollama + Llama** (local, free, privacy-preserving) ✅ Recommended
2. **OpenAI GPT** (cloud, best quality)
3. **Anthropic Claude** (cloud, alternative)

## Quick Start: Local-First Setup

### Option 1: Ollama + Coqui (Fully Local) ⭐ Recommended

This setup keeps everything on-device for maximum privacy:

```bash
# 1. Install Ollama
# macOS/Linux:
curl -fsSL https://ollama.ai/install.sh | sh

# 2. Pull Llama model
ollama pull llama3.2:3b  # 3B params, good balance
# or
ollama pull llama3.1:8b  # 8B params, better quality, slower

# 3. Install Coqui TTS
pip install TTS

# 4. Test
python tts_module.py --test
python llm_module.py --test
```

### Option 2: OpenAI (Cloud, Easiest)

```bash
# 1. Set API key
export OPENAI_API_KEY="your_key_here"

# 2. Test
python tts_module.py --backend openai --text "Hello world"
python llm_module.py --backend openai --prompt "Say hello"
```

## Detailed Setup

### TTS Setup

#### Coqui TTS (Local, Recommended)

**Installation:**
```bash
pip install TTS
```

**First run downloads model (~300MB):**
```python
from tts_module import TTSManager, TTSBackend

manager = TTSManager(preferred_backend=TTSBackend.COQUI)
audio_file = manager.speak("Hello, this is a test.")
print(f"Generated: {audio_file}")
```

**Available models:**
```python
# Fast (ljspeech)
TTSManager(preferred_backend=TTSBackend.COQUI, model="tts_models/en/ljspeech/fast_pitch")

# Best quality (multi-speaker VITS)
TTSManager(preferred_backend=TTSBackend.COQUI, model="tts_models/en/vctk/vits")
```

**Pros:**
- ✅ Fully local (no cloud)
- ✅ Good quality
- ✅ Free
- ✅ Privacy-preserving

**Cons:**
- ⚠️ Slower than OpenAI (2-5s vs 0.5s)
- ⚠️ ~300MB model download
- ⚠️ Requires CPU/GPU resources

#### Piper TTS (Local, Very Fast)

**Installation:**
```bash
# macOS (Homebrew)
brew install piper-tts

# Linux
wget https://github.com/rhasspy/piper/releases/latest/download/piper_amd64.tar.gz
tar -xzf piper_amd64.tar.gz
sudo mv piper /usr/local/bin/

# Download model
wget https://github.com/rhasspy/piper/releases/download/v1.0.0/en_US-lessac-medium.onnx
```

**Usage:**
```python
from tts_module import TTSManager, TTSBackend

manager = TTSManager(preferred_backend=TTSBackend.PIPER)
audio_file = manager.speak("Hello, this is a test.")
```

**Pros:**
- ✅ Very fast (0.5-1s)
- ✅ Fully local
- ✅ Low resource usage

**Cons:**
- ⚠️ Requires separate installation
- ⚠️ Slightly robotic voice

#### OpenAI TTS (Cloud)

**Setup:**
```bash
export OPENAI_API_KEY="your_key_here"
```

**Usage:**
```python
from tts_module import TTSManager, TTSBackend

manager = TTSManager(preferred_backend=TTSBackend.OPENAI)
audio_file = manager.speak("Hello, this is a test.")
```

**Available voices:**
- `alloy` (neutral)
- `echo` (male)
- `fable` (female, warm)
- `onyx` (male, deep)
- `nova` (female, energetic)
- `shimmer` (female, soft)

**Pros:**
- ✅ Fastest (0.3-0.5s)
- ✅ Best quality
- ✅ Multiple voices

**Cons:**
- ⚠️ Requires internet
- ⚠️ Costs money ($0.015/1K chars)
- ⚠️ Privacy concerns

### LLM Setup

#### Ollama + Llama (Local, Recommended)

**Installation:**

1. **Install Ollama:**
   ```bash
   # macOS/Linux
   curl -fsSL https://ollama.ai/install.sh | sh

   # Windows
   # Download from: https://ollama.ai/download
   ```

2. **Pull model:**
   ```bash
   # Recommended models for Alzheimer's care:

   # Fast, basic (1B params, ~1GB)
   ollama pull llama3.2:1b

   # Good balance (3B params, ~2GB) ⭐
   ollama pull llama3.2:3b

   # Best quality (8B params, ~5GB)
   ollama pull llama3.1:8b

   # Alternative: Mistral (7B params, ~4GB)
   ollama pull mistral:7b
   ```

3. **Verify:**
   ```bash
   ollama list
   ```

**Usage:**
```python
from llm_module import LLMManager, LLMBackend

manager = LLMManager(preferred_backend=LLMBackend.OLLAMA)

response = manager.generate(
    prompt="Describe a living room in a reassuring way.",
    system="You are a calm companion for someone with memory impairment."
)
print(response)
```

**Performance:**
- **llama3.2:1b**: ~50 tokens/sec (M1 Mac), good for simple tasks
- **llama3.2:3b**: ~30 tokens/sec, good balance
- **llama3.1:8b**: ~15 tokens/sec, best quality

**Pros:**
- ✅ Fully local (no cloud)
- ✅ Free
- ✅ Privacy-preserving
- ✅ Works offline

**Cons:**
- ⚠️ Slower than OpenAI (2-5s vs 0.5s)
- ⚠️ Requires significant disk space (1-5GB per model)
- ⚠️ Slightly lower quality than GPT-4

#### OpenAI GPT (Cloud)

**Setup:**
```bash
export OPENAI_API_KEY="your_key_here"
```

**Usage:**
```python
from llm_module import LLMManager, LLMBackend

manager = LLMManager(preferred_backend=LLMBackend.OPENAI)
response = manager.generate(prompt="...", system="...")
```

**Models:**
- `gpt-4o-mini` (default, fast, cheap)
- `gpt-4o` (best quality, more expensive)

#### Anthropic Claude (Cloud Alternative)

**Setup:**
```bash
export ANTHROPIC_API_KEY="your_key_here"
pip install anthropic
```

**Usage:**
```python
from llm_module import LLMManager, LLMBackend

manager = LLMManager(preferred_backend=LLMBackend.ANTHROPIC)
response = manager.generate(prompt="...", system="...")
```

## Using in Scenarios

### Scenario 1: Context-aware Narration

```python
from llm_module import generate_scene_narration, LLMManager, LLMBackend
from tts_module import TTSManager, TTSBackend

# Use local backends
llm = LLMManager(preferred_backend=LLMBackend.OLLAMA)
tts = TTSManager(preferred_backend=TTSBackend.COQUI)

# Generate narration
text = generate_scene_narration(
    people=[{"name": "Sarah", "relationship": "granddaughter"}],
    objects=[{"label": "couch"}, {"label": "window"}],
    place="living room",
    time_of_day="daytime",
    llm_manager=llm
)

print(f"Narration: {text}")

# Convert to speech
audio_file = tts.speak(text)
print(f"Audio: {audio_file}")

# Play audio (macOS)
import subprocess
subprocess.run(["afplay", audio_file])
```

**Expected output:**
```
Narration: You're in your living room with Sarah, your granddaughter.
There's a couch in front of you and a window to your left. It's daytime.
You're safe.
Audio: /tmp/tts_abc123.wav
```

### Scenario 2: Face Recognition Response

```python
from llm_module import generate_face_recognition_response

text = generate_face_recognition_response(
    name="Sarah",
    relationship="granddaughter",
    context="Usually visits in the afternoons",
    llm_manager=llm
)

audio_file = tts.speak(text)
```

### Scenario 3: Routine Extraction

```python
from llm_module import extract_routine_from_conversation, generate_routine_reminder

# Extract routine from conversation
conversation = "Don't forget, you water the plants every morning."
routine = extract_routine_from_conversation(conversation, llm_manager=llm)

print(routine)
# {
#   "task": "Water plants",
#   "frequency": "daily",
#   "time_of_day": "morning",
#   "original_text": "water the plants every morning"
# }

# Generate reminder
reminder = generate_routine_reminder(
    task="water your plants",
    time_of_day="morning",
    llm_manager=llm
)

audio_file = tts.speak(reminder)
```

## Auto-Selection

Both `TTSManager` and `LLMManager` auto-select the best available backend:

```python
from tts_module import TTSManager
from llm_module import LLMManager

# Auto-selects: Coqui > Piper > System > OpenAI
tts = TTSManager()
audio = tts.speak("Hello")
print(f"Using TTS backend: {tts.get_active_backend()}")

# Auto-selects: Ollama > OpenAI > Anthropic
llm = LLMManager()
response = llm.generate("Say hello")
print(f"Using LLM backend: {llm.get_active_backend()}")
```

**Priority order (local-first):**

**TTS:**
1. Coqui (local, best quality)
2. Piper (local, fastest)
3. System TTS (fallback)
4. OpenAI (cloud)

**LLM:**
1. Ollama (local, privacy)
2. OpenAI (cloud, best quality)
3. Anthropic (cloud, alternative)

## Testing

### Test TTS Backends

```bash
# Test all available backends
python tts_module.py --test

# Test specific backend
python tts_module.py --backend coqui --text "Hello world"
python tts_module.py --backend openai --text "Hello world"
```

### Test LLM Backends

```bash
# Test all available backends
python llm_module.py --test

# Test specific backend
python llm_module.py --backend ollama --prompt "Say hello"

# Test scenario
python llm_module.py --scenario narration --backend ollama
python llm_module.py --scenario routine_extract --backend ollama
```

## Performance Comparison

### TTS Performance

| Backend | Latency | Quality | Local | Notes |
|---------|---------|---------|-------|-------|
| OpenAI | 0.3-0.5s | Excellent | ❌ | Cloud, costs money |
| Coqui | 2-5s | Good | ✅ | ~300MB download |
| Piper | 0.5-1s | Good | ✅ | Requires install |
| System | 1-2s | Basic | ✅ | Built-in |

### LLM Performance (on M1 MacBook)

| Backend | Latency | Quality | Local | Notes |
|---------|---------|---------|-------|-------|
| OpenAI GPT-4o-mini | 0.5-1s | Excellent | ❌ | Cloud, $0.15/1M tokens |
| Ollama llama3.2:1b | 2-3s | Good | ✅ | ~1GB |
| Ollama llama3.2:3b | 3-5s | Very Good | ✅ | ~2GB ⭐ |
| Ollama llama3.1:8b | 5-10s | Excellent | ✅ | ~5GB |

## Production Recommendations

### For Demos/Prototyping
- **LLM**: OpenAI GPT-4o-mini (fast, reliable)
- **TTS**: OpenAI TTS (best quality)

### For Production (Privacy-First)
- **LLM**: Ollama llama3.2:3b ⭐ (good balance)
- **TTS**: Coqui TTS ⭐ (good quality, local)

### For Offline/Edge Deployment
- **LLM**: Ollama llama3.2:1b (smaller, faster)
- **TTS**: Piper TTS (fastest local option)

## Troubleshooting

### Coqui TTS Issues

**Problem**: "ModuleNotFoundError: No module named 'TTS'"

```bash
pip install TTS
```

**Problem**: Slow first run

Coqui downloads models on first use (~300MB). This is normal.

**Problem**: "RuntimeError: CUDA not available"

Coqui can run on CPU. It's slower but works fine.

### Ollama Issues

**Problem**: "Connection refused"

```bash
# Check if Ollama is running
ollama list

# Start Ollama service (if needed)
ollama serve
```

**Problem**: "Model not found"

```bash
# Pull the model
ollama pull llama3.2:3b
```

**Problem**: Slow generation

Use smaller model:
```bash
ollama pull llama3.2:1b
```

### OpenAI Issues

**Problem**: "AuthenticationError"

```bash
export OPENAI_API_KEY="your_key_here"
```

## Environment Configuration

Add to your `.env` file:

```bash
# LLM Backend (ollama, openai, anthropic)
LLM_BACKEND=ollama
OLLAMA_MODEL=llama3.2:3b
OPENAI_MODEL=gpt-4o-mini

# TTS Backend (coqui, piper, openai, system)
TTS_BACKEND=coqui
OPENAI_TTS_MODEL=tts-1
OPENAI_TTS_VOICE=alloy

# API Keys (if using cloud)
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
```

## Integration with Orchestrator

Update `orchestrator.py` to use new modules:

```python
from llm_module import LLMManager, generate_scene_narration
from tts_module import TTSManager

# Initialize
llm_manager = LLMManager()  # Auto-selects best backend
tts_manager = TTSManager()

# In your orchestrator loop:
def handle_narration_request():
    scene = get_scene_state()

    text = generate_scene_narration(
        people=scene["people"],
        objects=scene["objects"],
        place="living room",
        time_of_day="daytime",
        llm_manager=llm_manager
    )

    audio_file = tts_manager.speak(text)
    # Play audio_file
```

## Summary

✅ **For maximum privacy**: Use Ollama + Coqui (fully local)
✅ **For best quality**: Use OpenAI GPT + OpenAI TTS (cloud)
✅ **For demo**: OpenAI (easiest setup)
✅ **For production**: Ollama llama3.2:3b + Coqui TTS (good balance)

Both systems support auto-selection, so you can deploy without explicitly choosing backends. The system will use local options first, falling back to cloud if needed.
