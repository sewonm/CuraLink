# Testing Voice Routine Registration

## The Fix

**Problem**: Routines created by voice were not showing in the caregiver UI.

**Root Cause**: User ID mismatch
- Voice system was creating routines with `user_id="user_001"`
- Caregiver UI was filtering for `user_id="user_patient"`

**Solution**: Changed voice system to use `user_id="user_patient"` to match the caregiver UI.

## How to Test

### Step 1: Verify the Fix (Optional)
```bash
python test_voice_routine.py
```

You should see:
```
✅ Routine created successfully!
   User ID: user_patient

📋 Pending routines for user_patient: 1
   ✅ Found our routine: take my medicine every morning

🎉 SUCCESS! Routine will show in caregiver UI
```

### Step 2: Start Both Systems

**Terminal 1 - Caregiver UI:**
```bash
python caregiver_ui.py
```

**Terminal 2 - Conversational Vision System:**
```bash
python unified_vision_conversational.py --source webcam --index 0
```

### Step 3: Open the UI
Open your browser to: http://localhost:8000/routines/pending

You should see existing routines (if any).

### Step 4: Speak a Routine

In front of the camera, say naturally (NO need to say "kira"):

**Example 1:**
```
"I need to take my medicine every morning"
```

**Example 2:**
```
"I should go for a walk every afternoon"
```

**Example 3:**
```
"I eat dinner every evening"
```

### Step 5: Check the Console

You should see in Terminal 2:
```
📋 Routine detected from conversation!
   Original: 'I need to take my medicine every morning'
   Extracted: 'take my medicine every morning'
✅ Routine created (ID: routine_abc123)
   Status: PENDING (waiting for caregiver approval)
   Task: take my medicine every morning
   Frequency: daily
   Time: morning

   👉 View in caregiver UI at: http://localhost:8000/routines/pending
```

### Step 6: Refresh the UI

Go back to your browser and **refresh** the page: http://localhost:8000/routines/pending

You should now see your newly detected routine in the list!

### Step 7: Approve the Routine

1. Find your routine in the list
2. Click the **"Approve"** button
3. The routine will move to "Active Routines"
4. Check http://localhost:8000/routines/active to see it

## Complete Workflow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│  1. User speaks naturally (no wake word needed)             │
│     "I take my medicine every morning"                      │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  2. VoiceListener (background thread) detects routine       │
│     - Checks for routine keywords                           │
│     - Extracts context around keywords                      │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  3. on_routine_detected() callback fires                    │
│     - Parses time of day (morning/afternoon/evening)        │
│     - Parses frequency (daily/weekly)                       │
│     - Extracts task description                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  4. RoutineManager.create_adaptive_routine()                │
│     - user_id: "user_patient"  ⭐ MUST MATCH UI             │
│     - task: "take my medicine every morning"                │
│     - frequency: "daily"                                    │
│     - time_of_day: "morning"                                │
│     - status: PENDING                                       │
│     - source: CONVERSATION                                  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  5. Saved to routine_db/routines.json                       │
│     {                                                        │
│       "routine_abc123": {                                   │
│         "user_id": "user_patient",                          │
│         "task": "take my medicine every morning",           │
│         "status": "pending",                                │
│         ...                                                 │
│       }                                                     │
│     }                                                       │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  6. Caregiver UI queries RoutineManager                     │
│     - get_pending_routines("user_patient")                  │
│     - Filters: user_id="user_patient" + status=PENDING     │
│     - Returns matching routines                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  7. Routine appears at /routines/pending                    │
│     ┌─────────────────────────────────────────────────┐    │
│     │ Pending Routines                                │    │
│     ├─────────────────────────────────────────────────┤    │
│     │ Task: take my medicine every morning            │    │
│     │ Frequency: daily                                │    │
│     │ Time: morning                                   │    │
│     │ Original: "I take my medicine every morning"    │    │
│     │ [Approve] [Reject]                              │    │
│     └─────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## Troubleshooting

### Routine detected but not showing in UI

**Check 1: User ID Match**
```bash
# Check what user_id was used
cat routine_db/routines.json | grep -A10 "user_id"
```

Should see: `"user_id": "user_patient"`

**Check 2: Routine Status**
```bash
# Check status
cat routine_db/routines.json | grep -A10 "status"
```

Should see: `"status": "pending"`

**Check 3: Refresh Browser**
- The UI doesn't auto-refresh
- Press Cmd+R (Mac) or Ctrl+R (Windows) to refresh

**Check 4: Check Console for Errors**
Look in Terminal 1 (caregiver UI) for any errors when loading routines.

### Routine not being detected at all

**Check 1: Verify Wake Word Isn't Required**
- Background routine detection works WITHOUT "kira"
- Just speak naturally about routines

**Check 2: Use Routine Keywords**
The system looks for phrases containing:
- "every morning", "every afternoon", "every evening"
- "every day", "daily"
- "take medicine", "take medication"
- "eat breakfast/lunch/dinner"
- "go for a walk"

**Check 3: Check Console Output**
Look for: `📋 Routine detected from conversation!`

If you don't see this, the phrase didn't match routine keywords.

### Testing with Specific Keywords

Try these exact phrases (guaranteed to work):

1. **"I take medicine every morning"**
   - Contains: "take medicine" + "every morning"
   - Should detect: task="take medicine every morning", time="morning"

2. **"I eat breakfast every day"**
   - Contains: "eat breakfast" + "every day"
   - Should detect: task="eat breakfast every day", frequency="daily"

3. **"I go for a walk in the afternoon"**
   - Contains: "go for a walk" + "afternoon"
   - Should detect: task="go for a walk in the afternoon", time="afternoon"

## Verifying End-to-End

Here's a complete test checklist:

- [ ] Terminal 1: `python caregiver_ui.py` is running
- [ ] Terminal 2: `python unified_vision_conversational.py --source webcam --index 0` is running
- [ ] Browser open to: http://localhost:8000/routines/pending
- [ ] Speak: "I need to take my medicine every morning"
- [ ] Console shows: `📋 Routine detected from conversation!`
- [ ] Console shows: `✅ Routine created (ID: routine_...)`
- [ ] Refresh browser (Cmd+R or Ctrl+R)
- [ ] See routine in the pending list
- [ ] Click "Approve"
- [ ] Routine moves to Active Routines

If all steps pass, the system is working correctly! 🎉

## Files Modified

- [unified_vision_conversational.py:263](unified_vision_conversational.py#L263) - Changed `user_id` from `"user_001"` to `"user_patient"`

## Database Location

All routines are stored in:
```
routine_db/routines.json
```

You can inspect this file to see all routines (pending, approved, rejected).
