# Scenarios 2 & 4: Face Recognition and Location Orientation

**Complete Implementation Guide**

## Overview

### Scenario 2: "Who is this?"

Context-aware face recognition with relationship information.

**Example**:
> User: *Presses '2'*
>
> AI: "This is Sarah, your granddaughter. She usually visits you in the afternoons."

### Scenario 4: "Where am I?"

Reassuring location/orientation without technical details.

**Example**:
> User: *Presses '4'*
>
> AI: "You're at home, in your living room. You can see your couch. Everything is okay."

## Quick Start

```bash
# Run unified system with all scenarios
python unified_vision.py --source webcam --index 0
```

**Controls**:
- **1** or **SPACE** → "What am I looking at?" (Scenario 1)
- **2** → "Who is this?" (Scenario 2)
- **4** → "Where am I?" (Scenario 4)
- **e** → Enroll face
- **m** → Toggle labels
- **q** → Quit

## Scenario 2: Face Recognition

### Features

✅ **Unknown person handling**
```
AI: "I don't recognize this person yet. Would you like to tell me who they are?"
```

✅ **Recognized with relationship**
```
AI: "This is Sarah, your granddaughter."
```

✅ **With context** (if notes added)
```
AI: "This is Sarah, your granddaughter. She usually visits you in the afternoons."
```

### How It Works

1. **Face Detection**: InsightFace detects all faces in frame
2. **Recognition**: Matches against enrolled face database
3. **Focus Selection**: Identifies person most likely being asked about (highest confidence)
4. **Response Generation**: Creates natural language response
5. **TTS**: Optionally converts to speech

### Face Enrollment

**During session**:
1. Press **'e'**
2. Enter name: `Sarah`
3. Enter relationship: `granddaughter`
4. Hold still for 10 frames
5. Face saved to database

**Adding context notes** (via caregiver UI later):
- "Usually visits in the afternoons"
- "Brings groceries on Wednesdays"
- "Lives nearby"

### Multiple People

If multiple faces detected, system responds about the person with highest confidence (closest/clearest face).

**Example with 2 people**:
```
Press '2':
AI: "This is Sarah, your granddaughter."

[Move camera to other person]

Press '2' again:
AI: "This is John, your son."
```

### Response Modes

#### Template Mode (Default)
```
"This is [name], your [relationship]."
```

Fast, predictable, works immediately.

#### LLM Mode (--llm flag)
```
"This is Sarah, your granddaughter. She's here to visit you today."
```

More natural, contextual phrasing.

## Scenario 4: Location Orientation

### Features

✅ **Home recognition**
```
AI: "You're at home, in your living room. Everything is okay."
```

✅ **Room-specific grounding**
```
Kitchen: "You're at home, in your kitchen. You can see your refrigerator."
Bedroom: "You're at home, in your bedroom. You can see your bed."
```

✅ **Reassurance-focused**
- No GPS coordinates (too technical)
- No "lost" framing (causes anxiety)
- Always positive, safe messaging

✅ **Familiar object grounding**
```
"You can see your [familiar object]."
```

Helps orient by referencing known objects.

### How It Works

1. **Place Detection**: Infers room from objects (couch → living room)
2. **Home/Away Determination**: Checks if in familiar place
3. **Context Building**: Identifies grounding objects
4. **Response Generation**: Creates reassuring message
5. **TTS**: Converts to calming voice

### Location Context Types

#### At Home (Familiar Room)
```
"You're at home, in your living room. You can see your couch. Everything is okay."
```

#### At Home (Unrecognized Room)
```
"You're at home. Everything is okay."
```

#### Neighborhood (Future Enhancement)
```
"You're in your neighborhood. You're close to home. Everything is okay."
```

### Response Principles

**DO**:
- ✅ "You're at home"
- ✅ "Everything is okay"
- ✅ "You're safe"
- ✅ Reference familiar objects

**DON'T**:
- ❌ GPS coordinates
- ❌ "You're lost"
- ❌ Alarm or panic phrasing
- ❌ Technical navigation details

## Integration: All Three Scenarios

The unified system combines all scenarios seamlessly:

```bash
python unified_vision.py --source webcam --index 0
```

### Usage Flow

1. **Start system** → Video feed with minimal labels
2. **Scenario 1** → Press **1** or **SPACE**: "What am I looking at?"
3. **Scenario 2** → Press **2**: "Who is this?"
4. **Scenario 4** → Press **4**: "Where am I?"
5. **Toggle labels** → Press **m** to show/hide overlays
6. **Enroll face** → Press **e** to add new person

### Example Session

```
# Start
python unified_vision.py --source webcam

# User sees living room
Press 1: "You're in your living room. There's a couch in front..."

# Family member enters
Press 2: "This is Sarah, your granddaughter."

# User feels disoriented
Press 4: "You're at home, in your living room. Everything is okay."

# User sees TV
Press 1: "You're in your living room. There's a tv in front of you..."
```

## Configuration

### Cooldown Periods

Prevents spam, encourages thoughtful use:

```python
# In unified_vision.py
NARRATION_COOLDOWN = 10.0          # Scenario 1
FACE_RECOGNITION_COOLDOWN = 5.0    # Scenario 2
LOCATION_COOLDOWN = 10.0           # Scenario 4
```

### Face Recognition Threshold

```python
FACE_SIM_THRESHOLD = 0.30  # Lower = stricter matching
```

### Enrollment Settings

```python
ENROLL_SAMPLES = 10        # Frames to capture
ENROLL_COOLDOWN_S = 2.0    # Min time between enrollments
```

## Advanced Features

### Adding Context to Faces

Edit `face_db/meta.json` to add notes:

```json
{
  "Sarah": {
    "relationship": "granddaughter",
    "updated_at": 1770446681.611,
    "notes": "Usually visits in the afternoons"
  }
}
```

These notes will be included in Scenario 2 responses.

### Custom Place Detection

Edit `scene_narrator.py` to add room types:

```python
# Office detection
office_items = ["desk", "computer", "monitor", "keyboard"]
if any(item in labels for item in office_items):
    return "office"
```

### Location Geofencing (Future)

For production, add GPS-based home detection:

```python
def is_at_home(lat, lon, home_coords, radius_m=100):
    from geopy.distance import distance
    return distance((lat, lon), home_coords).m < radius_m
```

## Customization

### Scenario 2: Custom Recognition Responses

Template mode in `unified_vision.py`:

```python
def _generate_template_recognition_response(self, name, relationship, context):
    # Customize greeting by time of day
    import datetime
    hour = datetime.datetime.now().hour

    if hour < 12:
        greeting = f"Good morning! This is {name}"
    else:
        greeting = f"This is {name}"

    # Add relationship and context
    parts = [f"{greeting}, your {relationship}."]
    if context:
        parts.append(context)

    return " ".join(parts)
```

### Scenario 4: Custom Location Responses

Add outdoor detection:

```python
def _generate_template_location_response(self, scene, location_context):
    if location_context.place == "outdoors":
        return "You're outside, near your home. Everything is okay."

    # ... rest of code
```

## Testing

### Test Each Scenario

```bash
# Start system
python unified_vision.py --source webcam --index 0

# Test Scenario 1
# Press 1 or SPACE
# Expected: Environment description

# Test Scenario 2 (need enrolled face)
# Press e, enroll yourself
# Press 2
# Expected: "This is [your name], ..."

# Test Scenario 4
# Press 4
# Expected: "You're at home..."
```

### Test Without Camera

```bash
# Test with video file
python unified_vision.py --source file --path demo.mp4 --loop
```

### Test Recognition Logic Alone

```python
# In Python console
from unified_vision import FaceRecognitionModule

recognizer = FaceRecognitionModule(use_llm=False)

# Test unknown person
response = recognizer.generate_recognition_response(None, None, 0.0)
print(response)
# "I don't recognize this person yet..."

# Test known person
response = recognizer.generate_recognition_response(
    "Sarah", "granddaughter", 0.85
)
print(response)
# "This is Sarah, your granddaughter."
```

## Troubleshooting

### Scenario 2: Face Not Recognized

**Symptoms**: Press '2', says "I don't see anyone"

**Check**:
1. Face enrolled? Press 'e' to enroll
2. Good lighting on face?
3. Face clearly visible (not too far)?
4. Threshold too high? Lower `FACE_SIM_THRESHOLD`

**Debug**:
```bash
# Check face database
cat face_db/meta.json
ls -la face_db/embeddings.npz
```

### Scenario 2: Wrong Person Recognized

**Symptoms**: Recognizes wrong name

**Solutions**:
1. Re-enroll with better lighting
2. Increase `ENROLL_SAMPLES` for more stable embeddings
3. Increase `FACE_SIM_THRESHOLD` for stricter matching

### Scenario 4: Wrong Room Detected

**Symptoms**: Says "kitchen" when in living room

**Solutions**:
1. Add more objects to room inference (edit `scene_narrator.py`)
2. Improve lighting so objects are detected
3. Lower YOLO confidence threshold for more detections

### No Audio Output

**Check**:
```bash
python tts_module.py --backend system --text "Test"
```

If fails, TTS not available - text still shows in terminal.

## Demo Script

### For Presentation

**Setup**:
```bash
# Enroll a volunteer ahead of time
python unified_vision.py --source webcam
# Press 'e', enroll as "Demo Volunteer" / "friend"
```

**Demo Flow**:

1. **Start**: `python unified_vision.py --source webcam`

2. **Scenario 1**: "Let's start with environmental awareness"
   - Press 1: "What am I looking at?"
   - AI describes room with context

3. **Scenario 2**: "Now let's recognize someone"
   - Volunteer enters frame
   - Press 2: "Who is this?"
   - AI: "This is Demo Volunteer, your friend."

4. **Scenario 4**: "What if they're disoriented?"
   - Press 4: "Where am I?"
   - AI: "You're at home, in your [room]. Everything is okay."

5. **Show labels**: Press 'm' to toggle

6. **Emphasize**:
   - "Three key scenarios working together"
   - "Context-aware, not just detection"
   - "Reassuring, clinically aligned"
   - "Privacy-first (all local)"

## Performance

### Response Times (Template Mode)

- **Scenario 1**: <100ms processing + 1-2s TTS
- **Scenario 2**: <50ms (just lookup) + 1-2s TTS
- **Scenario 4**: <50ms + 1-2s TTS

### Response Times (LLM Mode, Ollama 3.2:3b)

- **Scenario 1**: 2-4s LLM + 1-2s TTS = ~5s total
- **Scenario 2**: 2-4s LLM + 1-2s TTS = ~5s total
- **Scenario 4**: 2-4s LLM + 1-2s TTS = ~5s total

## Summary

### Scenario 2: Face Recognition ✅
- ✅ Unknown person handling
- ✅ Recognized with relationship
- ✅ Optional context notes
- ✅ Multiple person support
- ✅ Template and LLM modes

### Scenario 4: Location Orientation ✅
- ✅ Home/away detection
- ✅ Room-specific responses
- ✅ Familiar object grounding
- ✅ Reassurance-focused (no panic)
- ✅ Template and LLM modes

### All Together ✅
```bash
python unified_vision.py --source webcam --index 0
```

Press:
- **1** → "What am I looking at?"
- **2** → "Who is this?"
- **4** → "Where am I?"

**All scenarios working together in one system!**
