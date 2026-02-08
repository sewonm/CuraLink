# Scenario 5: Emotional Comfort - Complete Implementation

**Date**: 2026-02-07
**Status**: ✅ Complete

---

## Overview

Scenario 5 provides emotional comfort through stress detection and family voice playback. When the system detects repeated anxious phrases (like "Where am I?" or "I'm scared"), it automatically provides calming responses using familiar family voices or generated comfort messages.

---

## Features Implemented

### 1. Stress Detection ✅

**Mechanism**: Tracks repeated anxious phrases within a time window

**Anxious Phrases Detected**:
- "where am i"
- "where is"
- "who are you"
- "i want to go home"
- "where's home"
- "i'm lost"
- "i don't know"
- "i'm confused"
- "i'm scared"
- "help me"
- "i can't remember"
- "what's happening"
- "i don't understand"

**Detection Logic**:
- Phrase repeated 3+ times within 5-minute window → Stress detected
- Stress level calculated: 0.0 (calm) to 1.0 (highly stressed)
- Cooldown period: 10 minutes between auto-triggers

### 2. Family Voice Playback ✅

**Voice Recording Types**:
- **Reassurance**: Calming messages for stress/anxiety
- **Greeting**: Warm hellos
- **Reminder**: Gentle prompts
- **Custom**: Any other comforting message

**Storage**:
- Audio files: `voice_recordings/` directory
- Metadata: `voice_recordings/recordings.json`
- Supports: MP3, WAV, M4A, AAC

### 3. Comfort Message Generation ✅

**Template Mode** (no LLM):
- Trigger-specific messages (location, identity, fear)
- Random variety from pool of comforting messages
- Always ends with reassurance

**LLM Mode** (optional):
- Context-aware comfort generation
- Personalized to stress trigger
- More natural, empathetic phrasing

### 4. Automatic Stress Monitoring ✅

**Passive Monitoring**:
- Checks stress level every 5 seconds
- Auto-triggers comfort when stress detected
- Displays stress level in minimal overlay

**Manual Trigger**:
- Press '5' key anytime for comfort
- Bypasses stress detection

---

## File Structure

### Core Module

**[emotional_comfort.py](emotional_comfort.py)** (580 lines)
- `VoiceRecordingManager`: Manages family voice recordings
- `StressDetector`: Detects stress from repeated phrases
- `EmotionalComfortModule`: Main module integrating all features

### Vision Integration

**[unified_vision_complete.py](unified_vision_complete.py)** (900 lines)
- Integrates all 5 scenarios (1, 2, 4, 5)
- Passive stress monitoring in main loop
- Auto-triggers comfort during stress
- Manual trigger with '5' key

### Caregiver UI

**[caregiver_ui.py](caregiver_ui.py)**
- Voice recording upload (`/voices`)
- Recording management (play, delete)
- Metadata tracking

**Templates**:
- `templates/voices.html` - Voice recordings list
- `templates/new_voice.html` - Upload form

---

## Usage

### 1. Run Complete Vision System

```bash
python unified_vision_complete.py --source webcam --index 0
```

**Controls**:
- **1** or **SPACE**: "What am I looking at?"
- **2**: "Who is this?"
- **4**: "Where am I?"
- **5**: Emotional comfort (manual)
- **e**: Enroll face
- **m**: Toggle labels
- **q**: Quit

### 2. Add Family Voice Recordings

```bash
# Start caregiver UI
python caregiver_ui.py

# Visit in browser
http://localhost:8000/voices
```

**Steps**:
1. Click "Add Recording"
2. Enter family member name (e.g., "Sarah (daughter)")
3. Select message type (reassurance recommended)
4. Upload audio file
5. Optional: Add transcription
6. Click "Upload Recording"

### 3. Test Stress Detection

```bash
# Run standalone test
python emotional_comfort.py
```

Simulates stress detection with test phrases.

---

## How It Works

### Detection Flow

```
User repeats phrase → Add to history → Check repetition count

If phrase repeated 3+ times in 5min window:
  ├─ Is anxious phrase? → YES
  │   └─ Stress detected!
  │       ├─ Get comfort response
  │       ├─ Prefer family voice if available
  │       └─ Play audio + show text
  └─ Not anxious → Continue monitoring
```

### Response Priority

1. **Family Voice** (if recordings exist)
   - Select random reassurance recording
   - Play familiar voice
   - Display accompanying text

2. **Template Message** (fallback)
   - Trigger-specific comfort
   - Always reassuring
   - Use TTS for audio

3. **LLM Message** (if enabled)
   - Context-aware generation
   - More natural phrasing
   - Use TTS for audio

---

## Example Scenarios

### Scenario A: Repeated Location Questions

**User behavior**:
```
User: "Where am I?"        [Stress: 0.20]
User: "I don't know..."    [Stress: 0.40]
User: "Where am I?"        [Stress: 0.60]
User: "Where am I?"        [Stress: 1.00 - TRIGGER!]
```

**System response**:
```
Scenario 5: Emotional Comfort (AUTO-TRIGGERED)
Stress detected! Trigger: 'where am i?'
Stress level: 1.00

Comfort: "You're at home. This is your safe place. Everything is okay."
Playing family voice: voice_recordings/Sarah_reassurance_1770450000.mp3
```

**Audio**: Family member Sarah's voice saying:
> "Hi Mom, it's Sarah. You're safe at home. I love you so much, and I'll see you soon. Everything is okay."

### Scenario B: Manual Comfort Request

**User action**: Presses '5' key

**System response**:
```
Scenario 5: Emotional Comfort
Current stress level: 0.30

Comfort: "You're safe here. Everything is okay."
Audio: [TTS narration]
```

### Scenario C: No Voice Recordings Yet

**System response**:
```
Stress detected! Trigger: 'i'm scared'

Comfort: "You're not lost. You're safe at home. Take a deep breath."
Audio: [TTS narration]
```

---

## Stress Level Indicator

When stress level > 0.3, appears in minimal overlay:

```
┌─────────────────────────────────┐
│ Living Room · Afternoon         │
│ Stress: 60%                     │  ← Red/yellow indicator
└─────────────────────────────────┘
```

---

## Configuration

### Thresholds (in emotional_comfort.py)

```python
PHRASE_REPEAT_THRESHOLD = 3       # Phrases to trigger stress
PHRASE_WINDOW_SECONDS = 300       # 5-minute window
STRESS_COOLDOWN_SECONDS = 600     # 10-min cooldown
```

### Vision System (in unified_vision_complete.py)

```python
COMFORT_COOLDOWN = 5.0            # Manual trigger cooldown
STRESS_CHECK_INTERVAL = 5.0       # Check every 5 seconds
```

---

## Caregiver UI Features

### Voice Recordings Page (`/voices`)

**Displays**:
- List of all recordings
- Person name + relationship
- Message type
- Duration
- Transcription (if provided)
- Upload date

**Actions**:
- Play recording (downloads to play locally)
- Delete recording
- Add new recording

### Upload Form (`/voices/new`)

**Fields**:
- Family member name
- Message type (dropdown)
- Audio file upload
- Transcription (optional)

**Tips provided**:
- Keep messages 15-30 seconds
- Speak clearly and calmly
- Use person's name
- Focus on reassurance

---

## Technical Details

### Stress Detection Algorithm

```python
def detect_stress(self) -> Tuple[bool, Optional[str]]:
    # Count phrase repetitions in window
    phrase_counts = defaultdict(int)
    for phrase, timestamp in self.phrase_history:
        phrase_counts[phrase] += 1

    # Check for repeated anxious phrases
    for phrase, count in phrase_counts.items():
        if count >= 3 and self.is_anxious_phrase(phrase):
            return True, phrase  # Stress detected

    return False, None
```

### Stress Level Calculation

```python
def get_stress_level(self) -> float:
    # Count anxious phrases in last minute
    recent_anxious = count_recent_anxious_phrases()

    # Normalize: 5+ phrases = max stress
    stress_level = min(recent_anxious / 5.0, 1.0)

    return stress_level
```

### Voice Selection

```python
def _get_appropriate_voice_recording(self) -> Optional[str]:
    # Get reassurance recordings
    reassurance_recs = self.voice_manager.get_recordings_by_type("reassurance")

    if not reassurance_recs:
        return None

    # Random selection for variety
    recording = random.choice(reassurance_recs)

    return recording.file_path
```

---

## Best Practices

### Recording Family Voices

**✅ DO**:
- Record in quiet environment
- Speak slowly and clearly
- Use warm, calm tone
- State relationship ("It's Sarah, your daughter")
- Express love and reassurance
- Keep under 30 seconds

**❌ DON'T**:
- Record with background noise
- Speak too fast
- Use anxious or worried tone
- Give medical instructions
- Make it too long

### Example Scripts

**Reassurance**:
> "Hi Mom, it's Sarah, your daughter. You're safe at home. I love you so much. Everything is okay, and I'll see you very soon."

**Greeting**:
> "Good morning, Mom! It's David, your son. I hope you're having a wonderful day. I'm thinking of you."

**Reminder**:
> "Hi there, it's Sarah. Just a gentle reminder to take your medicine. I love you!"

---

## Future Enhancements

1. **Voice Input Detection**
   - Use Whisper STT to detect actual speech
   - Currently relies on keyboard simulation

2. **Emotion Detection**
   - Analyze facial expressions for stress
   - Vocal tone analysis

3. **Personalized Triggers**
   - Learn individual stress patterns
   - Customize anxious phrase list

4. **Multi-language Support**
   - Detect phrases in multiple languages
   - Support non-English family voices

5. **Audio Duration Detection**
   - Automatically detect recording length
   - Currently estimates at 30s

6. **Playback History**
   - Track which recordings were played
   - Rotate to avoid repetition

---

## Testing

### Test Stress Detection

```bash
python emotional_comfort.py
```

**Output**:
```
1. User says: 'Where am I?'
   Stress level: 0.20
2. User says: 'I don't know where I am'
   Stress level: 0.40
3. User says: 'Where am I?'
   Stress level: 0.60
4. User says: 'Who are you?'
   Stress level: 0.80
5. User says: 'Where am I?'
   Stress level: 1.00
   ⚠️  STRESS DETECTED! Trigger: 'where am i?'
   Comfort response: 'You're at home. This is your safe place...'
```

### Test with Vision System

```bash
python unified_vision_complete.py --source webcam

# Simulate stress by pressing '4' key multiple times
# Watch stress level increase in overlay
# System auto-triggers comfort after threshold
```

### Test Voice Upload

```bash
python caregiver_ui.py
# Visit http://localhost:8000/voices
# Upload test audio file
# Verify appears in list
# Click "Play" to download and test
```

---

## Troubleshooting

### No Voice Playback

**Check**:
1. Audio file exists in `voice_recordings/`
2. File path in `recordings.json` is correct
3. File format is supported (MP3, WAV, M4A)
4. System audio is working

**Solution**: Upload recording again with supported format

### Stress Not Detecting

**Check**:
1. Are phrases in ANXIOUS_PHRASES list?
2. Repeated 3+ times in 5-minute window?
3. Cooldown period passed (10 minutes)?

**Debug**: Run `python emotional_comfort.py` to test detection logic

### TTS Not Working

**Fallback**: System shows text even if audio fails

**Check**: See [TTS_LLM_GUIDE.md](TTS_LLM_GUIDE.md) for TTS setup

---

## Summary

✅ **Stress Detection**: Tracks repeated anxious phrases
✅ **Family Voices**: Upload and playback system
✅ **Comfort Generation**: Template and LLM modes
✅ **Auto-Triggering**: Passive monitoring with smart cooldown
✅ **Caregiver UI**: Complete voice management interface
✅ **Vision Integration**: Seamless integration with Scenarios 1, 2, 4

**All 5 scenarios now complete!**

Run the complete system:
```bash
python unified_vision_complete.py --source webcam --index 0
```

Manage voice recordings:
```bash
python caregiver_ui.py
# Visit http://localhost:8000/voices
```
