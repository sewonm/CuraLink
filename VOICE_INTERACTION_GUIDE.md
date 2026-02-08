# Voice Interaction Guide

**Complete Voice Control for Alzheimer's Assistant**

Say "cura" + your question. No buttons needed!

---

## Quick Start

### 1. Install Dependencies

```bash
# macOS
brew install portaudio
pip install SpeechRecognition pyaudio

# Linux (Ubuntu/Debian)
sudo apt-get install portaudio19-dev python3-pyaudio
pip install SpeechRecognition pyaudio

# Windows
pip install SpeechRecognition pyaudio
```

### 2. Run Voice-Enabled System

```bash
python unified_vision_voice.py --source webcam --index 0
```

### 3. Start Talking!

**Say**: "Cura, what am I looking at?"

**AI responds**: "You're in your living room. There's a couch in front of you..."

---

## Voice Commands

### Wake Word: "Cura"

All commands start with "cura" (like "Alexa" or "Hey Siri")

### Scenario 1: Environment Description

**Say**:
- "Cura, what am I looking at?"
- "Cura, what's around me?"
- "Cura, describe what I see"

**AI responds**: Describes your environment, objects, people

### Scenario 2: Face Recognition

**Say**:
- "Cura, who is this?"
- "Cura, who is that person?"
- "Cura, do I know them?"

**AI responds**: "This is Sarah, your granddaughter."

### Scenario 4: Location Orientation

**Say**:
- "Cura, where am I?"
- "Cura, where is this?"
- "Cura, am I home?"

**AI responds**: "You're at home, in your living room. Everything is okay."

### Scenario 5: Emotional Comfort (Automatic)

**No wake word needed** - system detects stress automatically:

**If you say** (multiple times):
- "Where am I?"
- "I'm scared"
- "I'm confused"
- "I'm lost"
- "Help me"

**AI automatically responds**: Plays family voice recording or comforting message

---

## Continuous Listening (Scenario 3)

The system **always listens** for routine-related phrases:

**Examples**:
- "I need to take my medicine at 8 AM"
- "Remind me to call Sarah every morning"
- "Don't forget to water the plants"

**What happens**:
1. System detects potential routine
2. Logs it for caregiver review
3. Caregiver approves/rejects via dashboard
4. Approved routines trigger reminders

---

## How It Works

### Wake Word Detection

```
You: "Cura, what am I looking at?"
     └─ Wake word detected: "cura"
         └─ Command captured: "what am I looking at"
             └─ Intent classified: "environment"
                 └─ Scenario 1 triggered
                     └─ AI responds with environment description
```

### Intent Classification

The system understands natural variations:

**Environment Intent**:
- "what am I looking at"
- "what's around me"
- "describe this place"
- "tell me what I see"

**Face Recognition Intent**:
- "who is this"
- "who's that person"
- "do I know them"
- "who's here with me"

**Location Intent**:
- "where am I"
- "where is this"
- "am I home"
- "what place is this"

**Comfort Intent** (automatic):
- "i'm scared"
- "i'm confused"
- "i'm lost"
- "help me"
- "i don't understand"

### Stress Detection (Automatic)

```
Phrase History:
1. "Where am I?" [Stress: 20%]
2. "I don't know..." [Stress: 40%]
3. "Where am I?" [Stress: 60%]
4. "Where am I?" [Stress: 100% - TRIGGER!]

System auto-triggers Scenario 5:
→ Plays family voice recording
→ "Hi Mom, you're safe at home. I love you."
```

---

## Voice vs Keyboard

### Voice-Enabled Mode (Default)

```bash
python unified_vision_voice.py --source webcam
```

**Features**:
- Voice commands with "cura" wake word
- Keyboard controls still work (1, 2, 4, 5, e, m, q)
- Best for testing/development

### Voice-Only Mode

```bash
python unified_vision_voice.py --source webcam --voice-only
```

**Features**:
- ONLY voice commands (no keyboard)
- More natural for patient use
- Press 'q' to quit (only keyboard key that works)

---

## Examples

### Example 1: Morning Routine

**User**: "Cura, what am I looking at?"

**AI**: "You're in your kitchen. There's a refrigerator in front of you, and a table to your left. It's morning. You're safe."

**User**: "Cura, who is this?"

**AI**: "This is David, your son. He usually visits you in the mornings."

**User**: "I need to take my medicine at 9 AM every day"

**System**: [Logs routine for caregiver approval]

### Example 2: Disorientation

**User**: "Where am I?"

**System**: [No wake word, but tracked for stress]

**User**: "Where am I?"

**System**: [Stress level increasing...]

**User**: "Where am I?"

**System**: [STRESS DETECTED - Auto-triggered]

**AI**: [Plays family voice] "Hi Mom, it's Sarah. You're safe at home. I love you so much. Everything is okay."

### Example 3: Visitor

**User**: "Cura, who is this person?"

**AI**: "I don't recognize this person yet. Would you like to tell me who they are?"

**User**: "This is my friend Emily"

**System**: [Enrollment workflow starts]

---

## Configuration

### Wake Word

Change in `voice_interaction.py`:

```python
WAKE_WORD = "cura"  # Change to "assistant", "helper", etc.
```

### Command Timeout

How long to wait for command after wake word:

```python
WAKE_WORD_TIMEOUT = 10.0  # 10 seconds
```

### Intent Keywords

Add your own phrases in `voice_interaction.py`:

```python
SCENARIO_INTENTS = {
    "environment": [
        "what am i looking at",
        "what's around me",
        # Add more...
    ],
    # ...
}
```

### Routine Keywords

Phrases that trigger routine detection:

```python
ROUTINE_KEYWORDS = [
    "i need to",
    "remind me",
    "don't forget",
    # Add more...
]
```

---

## Audio Setup

### Microphone Selection

System uses default microphone. To change:

```python
# In voice_interaction.py
self.microphone = sr.Microphone(device_index=1)  # Use specific mic
```

List available microphones:

```python
import speech_recognition as sr
for index, name in enumerate(sr.Microphone.list_microphone_names()):
    print(f"{index}: {name}")
```

### Noise Calibration

System auto-calibrates for 2 seconds at startup.

For noisy environments:

```python
# Increase calibration time
self.recognizer.adjust_for_ambient_noise(source, duration=5)
```

### Speech Recognition Engine

Default: Google Speech Recognition (free, requires internet)

Alternative (offline):

```python
# Install: pip install pocketsphinx
text = self.recognizer.recognize_sphinx(audio)
```

---

## Troubleshooting

### "speech_recognition not installed"

```bash
pip install SpeechRecognition pyaudio
```

**macOS**: Install portaudio first
```bash
brew install portaudio
```

**Linux**: Install pyaudio dev package
```bash
sudo apt-get install portaudio19-dev python3-pyaudio
```

### "No microphone detected"

Check microphone access:
- macOS: System Preferences → Security & Privacy → Microphone
- Windows: Settings → Privacy → Microphone
- Linux: Check `arecord -l`

### Wake word not detecting

**Check**:
1. Speak clearly: "CURA, what am I looking at?"
2. Increase microphone volume
3. Reduce background noise
4. Check console for speech recognition output

**Debug**:
```bash
python voice_interaction.py
# Watch console for recognized text
```

### Commands not working

**Check**:
1. Did you say wake word first?
2. Pause slightly after "cura"
3. Speak command within 10 seconds
4. Command must match intent keywords

**Example of correct phrasing**:
```
"Cura" [pause 0.5s] "what am I looking at?"
```

### Continuous recognition errors

**If getting**:
```
Speech recognition error: [Errno 2] No such file or directory
```

**Solution**: Internet connection required for Google Speech Recognition

**Or use offline**:
```bash
pip install pocketsphinx
```

Then edit `voice_interaction.py` to use `recognize_sphinx()`

---

## Performance

### Response Times

**Wake word → Response**:
1. Wake word detected: ~0.5s
2. Speech recognition: ~1-2s
3. Intent classification: <0.1s
4. Scenario processing: ~0.5-5s (depends on LLM)
5. TTS generation: ~1-2s

**Total**: 3-10 seconds from wake word to audio response

### Optimization Tips

1. **Use template mode** (no LLM):
   ```bash
   python unified_vision_voice.py --source webcam
   # Much faster than --llm
   ```

2. **Pre-load TTS**:
   - Pre-generate common responses
   - Store as audio files
   - Play directly without TTS

3. **Local STT** (offline, faster):
   ```bash
   pip install pocketsphinx
   # Edit code to use recognize_sphinx()
   ```

---

## Privacy & Security

### Data Handling

**Audio Processing**:
- Audio sent to Google Speech Recognition API (if using default)
- Text processed locally for intent classification
- No audio recorded or stored

**For Complete Privacy**:
Use offline STT:
```bash
pip install pocketsphinx
```

Then modify `voice_interaction.py`:
```python
text = self.recognizer.recognize_sphinx(audio)  # Offline
```

### Microphone Access

System requires microphone permission:
- macOS: Prompts on first run
- Windows: Check Privacy settings
- Linux: Usually no prompt needed

---

## Advanced Usage

### Custom Wake Word

Change to patient's preferred word:

```python
# In voice_interaction.py
WAKE_WORD = "assistant"  # or "helper", "buddy", etc.
```

**Then say**: "Assistant, what am I looking at?"

### Multiple Languages

System supports any language Google Speech Recognition supports:

```python
# In voice_interaction.py
text = self.recognizer.recognize_google(audio, language="es-ES")  # Spanish
```

### Custom Intents

Add new intents:

```python
SCENARIO_INTENTS = {
    # ... existing intents ...
    "medication": [
        "what's my medicine",
        "when do I take pills",
        "medication time",
    ],
}
```

Then add handler:

```python
def handle_medication():
    print("Checking medication schedule...")
    # Your code here
```

---

## Integration with Caregiver UI

### Routine Approval Workflow

1. **Patient says**: "I need to take my medicine at 8 AM every day"

2. **System detects**: Routine keyword "I need to" + time "8 AM" + frequency "every day"

3. **System logs**: Sends to `routine_db/routines.json` with status `PENDING`

4. **Caregiver reviews**: Via http://localhost:8000/routines/pending

5. **Caregiver approves**: Routine becomes active

6. **System reminds**: Patient reminded at 8 AM daily

### Voice Recordings (Scenario 5)

1. **Caregiver uploads**: Family voice via http://localhost:8000/voices

2. **System uses**: When stress detected

3. **Patient hears**: Familiar family voice instead of TTS

---

## Testing

### Test Voice Interaction Alone

```bash
python voice_interaction.py
```

**Output**:
```
Listening for wake word 'cura'...

Say 'cura' followed by a command:
  - 'cura, what am I looking at?'
  - 'cura, who is this?'
```

Try speaking and watch console output.

### Test with Vision System

```bash
python unified_vision_voice.py --source webcam

# Try each scenario:
# 1. "Cura, what am I looking at?"
# 2. "Cura, who is this?"
# 3. "Cura, where am I?"
# 4. Say "Where am I?" 3 times (no wake word)
# 5. Say "I need to take medicine at 8 AM"
```

---

## Summary

✅ **Wake Word**: "Cura" activates listening
✅ **Natural Language**: Understands variations of commands
✅ **Intent Classification**: Routes to correct scenario
✅ **Continuous Listening**: Detects routines and stress
✅ **Automatic Comfort**: No command needed for stress
✅ **Voice-Only Option**: No keyboard required

**All scenarios accessible by voice!**

**Run**:
```bash
python unified_vision_voice.py --source webcam --index 0
```

**Say**:
"Cura, what am I looking at?"

**Experience**: Hands-free, natural interaction with your Alzheimer's assistant.
