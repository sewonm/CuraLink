# Voice Recognition Improvements

## Changes Made

### 1. Wake Word Updated to "Kira"
- Changed from "cura" to "kira" throughout the system
- Updated in `voice_interaction.py` and `unified_vision_voice.py`

### 2. Enhanced Microphone Sensitivity
**File**: [voice_interaction.py](voice_interaction.py:225-227)
```python
self.recognizer.energy_threshold = 300  # Lower = more sensitive
self.recognizer.dynamic_energy_threshold = True
self.recognizer.pause_threshold = 0.8  # Seconds of silence
```

### 3. Increased Listen Timeout
**File**: [voice_interaction.py](voice_interaction.py:283)
- Changed from `timeout=1` to `timeout=5` seconds
- Gives more time to detect speech before timing out

### 4. Audio Feedback
**File**: [voice_interaction.py](voice_interaction.py:326)
- Plays a beep sound when wake word is detected
- User knows the system heard "kira"

### 5. Comprehensive Debug Output
Shows at every step:
- Microphone initialization and energy threshold
- When audio is captured (with byte size)
- Speech recognition API calls
- Wake word detection
- Intent classification results
- Callback execution

### 6. Better Command Routing
**File**: [voice_interaction.py](voice_interaction.py:442-485)
- Added debug output showing intent routing
- Shows which callback is being called
- Warns if callback is not set

## How to Use

### Run the system:
```bash
python unified_vision_voice.py --source webcam --index 0
```

### Voice commands:
1. Say **"kira"** - you'll hear a beep
2. Then say your command:
   - "What am I looking at?" → Describes scene
   - "Who is this?" → Identifies faces
   - "Where am I?" → Tells location
   - "I'm scared" or "I'm confused" → Emotional comfort

### What you'll see in debug output:

**When you speak "kira what am I looking at":**
```
🎤 DEBUG: Audio captured! Size: 98304 bytes, sending to recognition...
🔄 DEBUG: Calling Google Speech Recognition API...
✅ DEBUG: Recognized text: 'kira what am i looking at'
🔍 DEBUG: Checking for wake word 'kira' in 'kira what am i looking at'

✓ Wake word detected: 'kira' (count: 1)
[BEEP SOUND]
🔍 DEBUG: Command text after wake word: 'what am i looking at'
🔍 DEBUG: Classifying intent for: 'what am i looking at'
🔍 DEBUG: Intent result: environment, confidence: 0.75

🎯 DEBUG: _handle_command called with intent: environment, text: 'what am i looking at'
🔍 DEBUG: Routing to scenario handler for intent: environment
🎯 DEBUG: Calling on_environment callback

Scenario 1: What am I looking at?
AI: You're in a kitchen. There's a table and a chair...
[TTS PLAYS]
```

## TTS (Text-to-Speech) Fix

### Problem
TTS was not working because it was only initialized when using the `--llm` flag, but you were running without it.

### Solution
Modified [scene_narrator.py](scene_narrator.py:56-62) to initialize TTS independently of LLM:
```python
# Initialize TTS separately - it's always useful even without LLM
try:
    from tts_module import TTSManager
    self.tts_manager = TTSManager()
    logger.info(f"TTS backend: {self.tts_manager.get_active_backend()}")
except Exception as e:
    logger.warning(f"TTS not available: {e}")
```

### Result
- **TTS now works WITHOUT the `--llm` flag**
- Voice responses will be spoken for all scenarios
- You'll see debug output showing TTS generation and playback

### Debug Output You'll See

When a command triggers TTS:
```
🔊 DEBUG: Generating TTS audio...
🔊 DEBUG: TTS audio generated: /var/folders/.../tmp_audio_12345.mp3
🔊 DEBUG: Playing audio file: /var/folders/.../tmp_audio_12345.mp3
🔊 DEBUG: Audio playback started (PID: 12345)
```

If TTS is not available:
```
🔊 DEBUG: Generating TTS audio...
⚠️ DEBUG: TTS not available - no audio generated
```

## Troubleshooting

### If no TTS response:
- Look for: `🔊 DEBUG: TTS audio generated:`
- If you see `⚠️ DEBUG: TTS not available`, check if TTS dependencies are installed
- Check the startup logs for `TTS backend:` to see which TTS system is active
- Try installing TTS: `pip install openai` (if you have OpenAI API key)

### If wake word not detected:
- Check debug output shows: `✅ DEBUG: Recognized text:`
- If you see "google" or "recognition" - speech recognition IS working
- The issue is the wake word not being in the text
- Try saying "kira" more clearly and loudly

### If no audio captured:
- Look for: `🎤 DEBUG: Audio captured! Size: X bytes`
- If you don't see this, microphone may not be accessible
- Check system microphone permissions
- Run: `python -c "import speech_recognition as sr; print(sr.Microphone.list_microphone_names())"`

### If constant timeouts:
- This is normal! Shows: `⏱️ DEBUG: Listen timeout (no speech detected in 5s)`
- System is waiting for you to speak
- Only shows every 10 cycles to reduce noise

### Energy threshold too high:
- Check: `🔍 DEBUG: Ambient noise level after calibration: XXX`
- If over 1000, environment is very noisy
- Try speaking louder or moving to quieter location
