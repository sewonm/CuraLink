# Voice-Based Routine Registration Guide

## Overview

The system now automatically detects routines from natural conversation and registers them in the caregiver UI for approval. This is **Scenario 3: Adaptive Routines** integrated with the conversational AI.

## How It Works

### 1. Continuous Listening
The `VoiceListener` runs in a background thread and continuously listens for routine-related phrases, even without saying "kira".

### 2. Routine Keywords Detected
The system looks for phrases containing:
- "every morning", "every afternoon", "every evening"
- "every day", "daily"
- "every week", "weekly"
- "take medicine", "take medication"
- "eat breakfast", "eat lunch", "eat dinner"
- "go for a walk", "exercise"
- And more...

### 3. Auto-Registration
When detected, routines are:
- Extracted from the conversation
- Parsed for time and frequency
- Created with `PENDING` status
- Saved to `routine_db/routines.json`
- Displayed in caregiver UI for approval

## Example Conversations

### Example 1: Medicine Routine
```
User: "I need to take my medicine every morning"
                          ↓
System detects: "take medicine every morning"
                          ↓
Creates routine:
  - Task: "take my medicine every morning"
  - Frequency: daily
  - Time: morning
  - Status: PENDING

Output:
📋 Routine detected from conversation!
   Original: 'I need to take my medicine every morning'
   Extracted: 'take my medicine every morning'
✅ Routine created (ID: routine_a1b2c3d4e5f6)
   Status: PENDING (waiting for caregiver approval)
   Task: take my medicine every morning
   Frequency: daily
   Time: morning

   👉 View in caregiver UI at: http://localhost:8000/routines/pending
```

### Example 2: Exercise Routine
```
User: "I should go for a walk every afternoon"
                          ↓
System detects: "go for a walk every afternoon"
                          ↓
Creates routine:
  - Task: "go for a walk every afternoon"
  - Frequency: daily
  - Time: afternoon
  - Status: PENDING
```

### Example 3: Meal Routine
```
User: "I usually eat breakfast in the morning"
                          ↓
System detects: "eat breakfast in the morning"
                          ↓
Creates routine:
  - Task: "eat breakfast in the morning"
  - Frequency: daily
  - Time: morning
  - Status: PENDING
```

## Testing

### Step 1: Start the Conversational System
```bash
python unified_vision_conversational.py --source webcam --index 0
```

### Step 2: Start the Caregiver UI (separate terminal)
```bash
python caregiver_ui.py
```

Then open: http://localhost:8000

### Step 3: Speak Naturally
Just talk naturally about your routines. You DON'T need to say "kira" for routine detection!

**Try these phrases:**
- "I take my medicine every morning"
- "I need to take pills every day"
- "I go for a walk in the afternoon"
- "I eat dinner every evening"
- "I should exercise every week"

### Step 4: Check the UI
1. Go to http://localhost:8000/routines/pending
2. You'll see the detected routines listed
3. Click "Approve" or "Reject" for each routine

## Routine Detection Logic

### Time Detection
```python
if "morning" in text:
    time_of_day = "morning"
elif "afternoon" in text:
    time_of_day = "afternoon"
elif "evening" or "night" in text:
    time_of_day = "evening"
```

### Frequency Detection
```python
if "every day" or "daily" in text:
    frequency = "daily"
elif "every week" or "weekly" in text:
    frequency = "weekly"
```

## Caregiver UI Integration

### Viewing Pending Routines
Navigate to: `/routines/pending`

You'll see a table like:
```
┌──────────────┬────────────────────────────┬───────────┬──────────┬────────┐
│ ID           │ Task                       │ Frequency │ Time     │ Status │
├──────────────┼────────────────────────────┼───────────┼──────────┼────────┤
│ routine_abc  │ take my medicine every     │ daily     │ morning  │ PENDING│
│              │ morning                    │           │          │        │
├──────────────┼────────────────────────────┼───────────┼──────────┼────────┤
│ routine_def  │ go for a walk every        │ daily     │ afternoon│ PENDING│
│              │ afternoon                  │           │          │        │
└──────────────┴────────────────────────────┴───────────┴──────────┴────────┘
```

Each routine shows:
- Original text from conversation
- Auto-extracted task
- Detected frequency
- Detected time
- **Approve** or **Reject** buttons

### Approving Routines
1. Click "Approve" button
2. Routine status changes to `APPROVED`
3. Routine becomes active
4. Will trigger reminders at scheduled times

### Rejecting Routines
1. Click "Reject" button
2. Routine status changes to `REJECTED`
3. Routine will not be reminded

## File Storage

Routines are stored in: `routine_db/routines.json`

```json
{
  "routine_a1b2c3d4e5f6": {
    "id": "routine_a1b2c3d4e5f6",
    "user_id": "user_001",
    "task": "take my medicine every morning",
    "frequency": "daily",
    "time_of_day": "morning",
    "status": "pending",
    "source": "conversation",
    "original_text": "I need to take my medicine every morning",
    "notes": "Auto-detected from conversation",
    "created_at": 1707331234.567
  }
}
```

## Advanced: Using OpenAI for Better Parsing

Currently, the system uses simple keyword matching. For better parsing, you could enhance the `on_routine_detected` function to use OpenAI:

```python
def parse_routine_with_openai(routine_text: str) -> dict:
    """Use OpenAI to better parse routine details."""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Extract task, frequency, and time from routine text."},
            {"role": "user", "content": routine_text}
        ],
        functions=[{
            "name": "extract_routine",
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {"type": "string"},
                    "frequency": {"type": "string", "enum": ["once", "daily", "weekly"]},
                    "time_of_day": {"type": "string", "enum": ["morning", "afternoon", "evening"]}
                }
            }
        }]
    )
    # Parse and return
```

## Benefits

✅ **Automatic Detection** - No manual entry needed
✅ **Natural Conversation** - Just speak naturally
✅ **Caregiver Approval** - Safety check before activation
✅ **Full Tracking** - All routines stored and viewable
✅ **Background Listening** - Always monitoring (even without "kira")
✅ **Context Preserved** - Original conversation text saved

## Troubleshooting

### Routine not detected
- Check if the phrase contains routine keywords (see voice_interaction.py:ROUTINE_KEYWORDS)
- Make sure you're speaking clearly
- Check debug output for "📋 Routine detected"

### Routine detected but not saved
- Check `routine_db/routines.json` exists and is writable
- Look for error messages in console
- Check routine_module.py logs

### Can't see routine in UI
- Make sure caregiver UI is running (python caregiver_ui.py)
- Navigate to http://localhost:8000/routines/pending
- Refresh the page
- Check Status filter (should be "pending")

## Future Enhancements

Possible improvements:
1. **Better parsing** with OpenAI function calling
2. **User confirmation** - "Did you want me to remind you about X?"
3. **Smart scheduling** - Learn optimal times from user behavior
4. **Conflict detection** - Warn if routines overlap
5. **Reminder notifications** - Push notifications when routine is due
