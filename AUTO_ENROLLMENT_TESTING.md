# Auto Face Enrollment Testing Guide

## What Was Fixed

### 1. Variable Scoping Issue ✅
**File**: [unified_vision_conversational.py:215](unified_vision_conversational.py#L215)

Fixed the `nonlocal` statement to properly reference `meta`, `names`, and `embs` variables from the outer scope, allowing the face database to be reloaded after auto-enrollment.

**Change**:
```python
# Before
nonlocal last_response_time

# After
nonlocal last_response_time, meta, names, embs
```

### 2. Route Ordering Bug (404 Error) ✅
**File**: [caregiver_ui.py](caregiver_ui.py)

The `/people/new` route was defined AFTER `/people/edit/{name}`, causing FastAPI to match "new" as a path parameter instead of a specific route.

**Change**:
- Moved `/people/new` from line 458 to line 385 (before `/people/edit/{name}`)

**Route order now**:
1. `/people` (general list)
2. `/people/new` (specific route)
3. `/people/edit/{name}` (parameterized route)

## How Auto-Enrollment Works

### Scenario 1: Person Stays in Frame
1. System detects unknown face → starts tracking
2. Shows "Unknown: 1 (listening...)" on screen
3. Listens for conversation patterns:
   - "my name is John"
   - "I'm Mary"
   - "This is David"
   - "I am the son"
   - "I'm her daughter"
4. When name detected → automatically enrolls face
5. Saves photo, embedding, and metadata
6. Confirms via TTS: "I've added [Name] to the system"
7. Face immediately recognized in future frames

### Scenario 2: Person Leaves Frame Before Identification
1. System detects unknown face → starts tracking
2. Person visible for >1 second → face registered as "pending"
3. Person leaves frame (>3 seconds)
4. System prompts via TTS: "Who was that person?"
5. User responds: "That was John, my son"
6. System enrolls face with extracted information

## Testing Steps

### Prerequisites
```bash
# Terminal 1 - Caregiver UI
python caregiver_ui.py

# Terminal 2 - Conversational System
python unified_vision_conversational.py --source webcam --index 0

# Browser
http://localhost:8000
```

### Test 1: Auto-Enrollment While in Frame

1. **Position unknown person in camera view**
   - Should see "Unknown: 1 (listening...)" on screen

2. **Say wake word + introduction** (choose one):
   ```
   "kira, my name is Sarah"
   "kira, I'm Michael, the son"
   "kira, this is Jennifer, the daughter"
   ```

3. **Expected console output**:
   ```
   📋 Person info detected: Sarah
   📸 Auto-enrolling from conversation...
   ✅ Successfully enrolled: Sarah (Person)
   🔄 Reloading face database...
   ```

4. **Expected TTS**: "I've added Sarah to the system"

5. **Verify in browser**:
   - Refresh http://localhost:8000
   - See new person in "Registered People" section
   - Photo should be visible

6. **Test recognition**:
   - Person should now be recognized with name label
   - Green bounding box with name and relationship

### Test 2: Auto-Enrollment After Person Leaves

1. **Position unknown person in camera view**
   - Stay visible for 2-3 seconds
   - Should see "Unknown: 1 (listening...)"

2. **Leave the frame**
   - Wait 3+ seconds out of frame

3. **Expected TTS prompt**: "Who was that person?"

4. **Say wake word + identification**:
   ```
   "kira, that was Robert, my brother"
   "kira, his name is David"
   ```

5. **Expected**: Same enrollment process as Test 1

### Test 3: Fix Verification - Add Person Button

1. **Go to dashboard**: http://localhost:8000

2. **Click "+ Add Person" button**
   - Should navigate to form page (NOT show 404 error)

3. **Fill out form**:
   - Name: "Test Person"
   - Relationship: "Friend"
   - Upload a clear photo with one face

4. **Click "Add Person & Enroll Face"**
   - Should redirect to people page
   - Person should appear in list with photo

### Test 4: Multiple Unknown Faces

1. **Position 2+ unknown people in frame**
   - Should see "Unknown: 2 (listening...)" or higher

2. **Introduce first person**:
   ```
   "kira, my name is Alice"
   ```

3. **Expected**: Only Alice gets enrolled
   - Unknown count should decrease to 1
   - Alice should be recognized

4. **Introduce second person**:
   ```
   "kira, this is Bob, my friend"
   ```

5. **Expected**: Bob gets enrolled
   - Unknown count becomes 0
   - Both recognized

## Conversation Patterns Detected

### Name Patterns
- "my name is [Name]"
- "I'm [Name]"
- "I am [Name]"
- "this is [Name]"
- "call me [Name]"

### Relationship Patterns
- "I'm the son"
- "I am her daughter"
- "I'm his grandson"
- "I'm the granddaughter"
- "I'm the husband/wife"
- "I'm a friend"
- "I'm the neighbor"

### Combined Patterns
- "My name is John, I'm the son"
- "I'm Sarah, her daughter"
- "This is Michael, my brother"

## Debugging

### Unknown Face Not Detected

**Check console for**:
```
📸 Detected face: Unknown
```

If not appearing:
- Ensure face is clearly visible
- Check lighting conditions
- Face should be frontal (not profile)

### Name Not Being Extracted

**Check console for**:
```
📋 Person info detected: [Name]
```

If not appearing:
- Use exact patterns listed above
- Ensure wake word "kira" is said first
- Check if name starts with capital letter

### Face Not Being Enrolled

**Check console for errors**:
```
❌ Error enrolling from conversation: [error message]
```

Common issues:
- Photo directory doesn't exist → auto-created
- Multiple faces in best frame → uses first face
- Embeddings file corrupted → backup and recreate

### Database Not Reloading

**Symptom**: Face enrolled but still shows as "Unknown"

**Fix**: Variable scoping issue was already fixed, but verify:
```python
# Line 215 in unified_vision_conversational.py should have:
nonlocal last_response_time, meta, names, embs
```

## File Structure After Enrollment

```
face_db/
├── meta.json                    # Person metadata
├── embeddings.npz               # Face embeddings
└── photos/
    ├── Sarah.jpg               # Auto-enrolled photo (cropped)
    ├── Michael.jpg
    └── Jennifer.jpg
```

### meta.json Format
```json
{
  "Sarah": {
    "relationship": "Person",
    "notes": "Auto-enrolled from conversation",
    "updated_at": 1707340800.0,
    "photo": "photos/Sarah.jpg",
    "enrollment_source": "conversation"
  }
}
```

### embeddings.npz Contents
```
names: ["Sarah", "Michael", "Jennifer"]
embs: [[512-dim vector], [512-dim vector], [512-dim vector]]
```

## Integration Summary

### Files Modified

1. **[unified_vision_conversational.py:215](unified_vision_conversational.py#L215)**
   - Fixed variable scoping with `nonlocal meta, names, embs`

2. **[caregiver_ui.py:385](caregiver_ui.py#L385)**
   - Moved `/people/new` route before `/people/edit/{name}`

3. **[auto_face_enrollment.py](auto_face_enrollment.py)** (new file)
   - Complete auto-enrollment system with pattern matching

### Key Features Implemented

✅ **Real-time face tracking** - Assigns unique IDs to unknown faces
✅ **Conversation monitoring** - Extracts name/relationship from speech
✅ **Auto photo cropping** - Saves best frame of unknown face
✅ **Immediate recognition** - Reloads database after enrollment
✅ **TTS feedback** - Confirms enrollment to user
✅ **Graceful handling** - Prompts if person leaves before identification
✅ **Dashboard integration** - Shows enrolled faces with photos

## Troubleshooting Commands

### Check if person was added
```bash
cat face_db/meta.json | grep -A5 "Sarah"
```

### Check embeddings file
```bash
python3 -c "import numpy as np; d = np.load('face_db/embeddings.npz', allow_pickle=True); print('Names:', list(d['names'])); print('Embeddings shape:', d['embs'].shape)"
```

### View saved photo
```bash
open face_db/photos/Sarah.jpg  # macOS
```

### Clear all auto-enrolled faces (for testing)
```bash
# Backup first!
cp face_db/meta.json face_db/meta.json.backup
cp face_db/embeddings.npz face_db/embeddings.npz.backup

# Clear
rm face_db/photos/*.jpg
echo '{}' > face_db/meta.json
rm face_db/embeddings.npz
```

## Success Criteria

All tests pass when:
- ✅ Unknown faces tracked with unique IDs
- ✅ Name extracted from conversation patterns
- ✅ Face enrolled automatically with photo
- ✅ Immediate recognition after enrollment
- ✅ TTS confirmation spoken
- ✅ Person appears in dashboard with photo
- ✅ "+ Add Person" button works (no 404)
- ✅ Manual and auto enrollment both functional

## Next Steps

After successful testing, you can:
1. Add more relationship patterns in [auto_face_enrollment.py:42](auto_face_enrollment.py#L42)
2. Adjust unknown face timeout (currently 3 seconds)
3. Improve best frame selection criteria
4. Add confidence scoring for pattern matching
5. Support nickname extraction ("call me Mike" → Michael)
