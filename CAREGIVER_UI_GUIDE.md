# Caregiver Web UI Guide

## Overview

The Caregiver Web UI provides a dashboard for managing routines with two key workflows:

1. **Adaptive Routines** (Scenario 3A): Approve/reject routines detected from conversations
2. **Manual Routines** (Scenario 3B): Create routines manually with time and frequency

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the Server

```bash
python caregiver_ui.py
```

The server will start at: **http://localhost:8000**

### 3. Open in Browser

Navigate to: http://localhost:8000

## Features

### Dashboard

**URL**: http://localhost:8000

Shows overview:
- Number of pending routines (need approval)
- Number of active routines
- Quick action buttons

### Pending Routines (Adaptive)

**URL**: http://localhost:8000/routines/pending

**Purpose**: Review routines detected from conversations

**Example**:

Conversation:
> "Don't forget, you water the plants every morning."

System detects:
```
Task: Water the plants
Frequency: daily
Time: morning
Source: conversation
Original text: "Don't forget, you water the plants every morning."
```

**Caregiver actions**:
- ✅ **Approve**: Routine becomes active, will trigger reminders
- ❌ **Reject**: Routine is discarded

### Active Routines

**URL**: http://localhost:8000/routines/active

Shows all approved routines currently active.

**Features**:
- View all active reminders
- Temporarily disable/enable
- Delete routines

### New Routine (Manual)

**URL**: http://localhost:8000/routines/new

**Purpose**: Manually create a routine

**Fields**:
- **Task**: What to do (e.g., "Take evening medication")
- **Frequency**: Daily, Weekly, Monthly, Once
- **Time**: Specific time (08:00, 20:00) or period (morning, evening)
- **Notes**: Optional additional info

**Example**:
```
Task: Take evening medication
Frequency: daily
Time: 20:00
Notes: Prescribed by Dr. Smith
```

## Demo Walkthrough

### Scenario 1: Adaptive Routine (Conversation-based)

**Step 1**: Simulate conversation detection

```python
# In Python console or script
from routine_module import RoutineManager

manager = RoutineManager()

# Simulate system detecting routine from conversation
routine = manager.create_adaptive_routine(
    user_id="user_patient",
    task="Water the plants",
    frequency="daily",
    time_of_day="morning",
    original_text="Don't forget, you water the plants every morning.",
    notes="Detected from conversation with granddaughter Sarah"
)

print(f"Created pending routine: {routine.id}")
```

**Step 2**: Open caregiver UI

Navigate to: http://localhost:8000/routines/pending

**Step 3**: Review and approve

You'll see:
```
┌─────────────────────────────────────────────────────┐
│ Water the plants                                    │
│ [conversation] [daily] [morning]                    │
│                                                     │
│ "Don't forget, you water the plants every morning."│
│                                                     │
│ [✓ Approve] [✗ Reject]                             │
└─────────────────────────────────────────────────────┘
```

Click **"✓ Approve"**

**Step 4**: Verify in Active Routines

Navigate to: http://localhost:8000/routines/active

Routine now appears in active list.

### Scenario 2: Manual Routine

**Step 1**: Click "New Routine"

Navigate to: http://localhost:8000/routines/new

**Step 2**: Fill form

```
Task: Take evening medication
Frequency: daily
Time: 20:00
Notes: Blue pill, prescribed by Dr. Smith
```

Click **"Create Routine"**

**Step 3**: Verify

Routine immediately appears in Active Routines (auto-approved).

## Testing Routine Reminders

### Simulate Time-based Trigger

```python
from routine_module import RoutineManager
from datetime import datetime

manager = RoutineManager()

# Check what routines are due now
due = manager.get_due_routines(user_id="user_patient")

for routine in due:
    print(f"Due: {routine.task} at {routine.time_of_day}")

    # Generate reminder
    from llm_module import generate_routine_reminder, LLMManager
    from tts_module import TTSManager

    llm = LLMManager()
    tts = TTSManager()

    reminder = generate_routine_reminder(
        task=routine.task,
        time_of_day=routine.time_of_day,
        llm_manager=llm
    )

    print(f"Reminder: {reminder}")

    # Convert to speech
    audio_file = tts.speak(reminder)
    print(f"Audio: {audio_file}")

    # Mark as reminded
    manager.mark_reminded(routine.id)
```

**Expected output**:
```
Due: Take evening medication at 20:00
Reminder: It's 8 PM. Your evening medication is ready.
Audio: /tmp/tts_xyz789.wav
```

## API Endpoints

For integration with other systems:

### Get Pending Routines

```bash
curl http://localhost:8000/api/routines/pending
```

### Approve Routine

```bash
curl -X POST http://localhost:8000/routines/approve/{routine_id}
```

### Create Routine

```bash
curl -X POST http://localhost:8000/routines/create \
  -d "task=Water plants" \
  -d "frequency=daily" \
  -d "time_of_day=morning"
```

## Integration with Vision Pipeline

### Conversation Detection Flow

```
1. Microphone → Speech-to-Text (Whisper)
   ↓
2. Text → LLM (extract routine)
   ↓
3. If routine detected → Create pending routine
   ↓
4. Caregiver UI shows notification
   ↓
5. Caregiver approves/rejects
   ↓
6. If approved → Schedule reminders
```

**Code example**:

```python
from llm_module import extract_routine_from_conversation, LLMManager
from routine_module import RoutineManager

# User or family member speaks
conversation_text = "Don't forget, you water the plants every morning."

# Extract routine
llm = LLMManager()
routine_data = extract_routine_from_conversation(conversation_text, llm_manager=llm)

if routine_data:
    # Create pending routine
    manager = RoutineManager()
    routine = manager.create_adaptive_routine(
        user_id="user_patient",
        task=routine_data["task"],
        frequency=routine_data["frequency"],
        time_of_day=routine_data["time_of_day"],
        original_text=routine_data["original_text"],
        notes="Auto-detected from conversation"
    )

    print(f"New pending routine: {routine.id}")
    print("Caregiver notification sent!")
```

## Routine Scheduling

### Time Formats

**Specific time**:
- Format: `HH:MM` (24-hour)
- Examples: `08:00`, `13:30`, `20:00`
- Triggers: At exact time (± 5 minutes window)

**Period-based**:
- Options: `morning`, `afternoon`, `evening`, `night`
- Triggers:
  - morning: 5:00-5:15 AM
  - afternoon: 12:00-12:15 PM
  - evening: 5:00-5:15 PM
  - night: 9:00-9:15 PM

### Frequency Options

- **daily**: Every day
- **weekly**: Once per week (specify day)
- **monthly**: Once per month (specify date)
- **once**: One-time reminder

## UI Customization

### Styling

Edit `caregiver_ui.py`, find the `<style>` block in templates.

**Change colors**:
```css
.stat-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
```

**Change fonts**:
```css
body {
    font-family: 'Your Font', sans-serif;
}
```

### Adding Features

**Example: Add "Snooze" button**

In `caregiver_ui.py`:

```python
@app.post("/routines/snooze/{routine_id}")
async def snooze_routine(routine_id: str, hours: int = 1):
    """Snooze a routine for X hours."""
    # Implement snooze logic
    pass
```

In template:
```html
<form method="post" action="/routines/snooze/{{ routine.id }}">
    <button type="submit" class="btn-secondary">Snooze 1hr</button>
</form>
```

## Mobile Access

The UI is responsive and works on mobile devices.

**Access from phone**:
1. Find your computer's IP address:
   ```bash
   # macOS/Linux
   ifconfig | grep "inet "

   # Windows
   ipconfig
   ```

2. Open browser on phone:
   ```
   http://YOUR_COMPUTER_IP:8000
   ```

**For production**: Use proper domain with HTTPS.

## Production Deployment

### Security

**Add authentication**:

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

security = HTTPBasic()

def verify_caregiver(credentials: HTTPBasicCredentials = Depends(security)):
    # Check credentials against database
    if credentials.username != "caregiver" or credentials.password != "secret":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    return credentials.username

@app.get("/routines/pending", dependencies=[Depends(verify_caregiver)])
async def pending_routines_page(request: Request):
    # ... rest of code
```

### HTTPS

Use a reverse proxy (nginx) or cloud provider (Railway, Heroku):

```nginx
server {
    listen 443 ssl;
    server_name caregiver.example.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:8000;
    }
}
```

## Troubleshooting

### Port Already in Use

```bash
# Find process using port 8000
lsof -ti:8000 | xargs kill -9

# Or use different port
uvicorn caregiver_ui:app --port 8001
```

### Templates Not Found

Ensure `templates/` directory exists:
```bash
python caregiver_ui.py  # Creates templates automatically
```

### Routines Not Showing

Check database file:
```bash
cat routine_db/routines.json
```

Clear and restart:
```bash
rm -rf routine_db/
python caregiver_ui.py
```

## Testing Checklist

- [ ] Server starts successfully
- [ ] Dashboard loads
- [ ] Can create manual routine
- [ ] Manual routine appears in Active Routines
- [ ] Can create pending routine (via Python script)
- [ ] Pending routine appears in UI
- [ ] Can approve pending routine
- [ ] Approved routine moves to Active Routines
- [ ] Can reject pending routine
- [ ] Can disable/enable active routine
- [ ] Can delete routine
- [ ] Mobile access works

## Next Steps

1. **Add face registration UI**: Similar workflow for unknown faces
2. **Add activity logs**: Show all system actions
3. **Add notifications**: Email/SMS when new pending routines
4. **Add family voice upload**: For comfort mode (Scenario 5)
5. **Add user profiles**: Multiple patients per caregiver

## Summary

The Caregiver UI provides:

✅ **Adaptive routine approval**: Human-in-the-loop for conversation-detected routines
✅ **Manual routine entry**: Direct creation of scheduled reminders
✅ **Active routine management**: Enable/disable/delete
✅ **Clean, simple interface**: Easy for caregivers to use
✅ **Privacy-preserving**: All data stored locally
✅ **Ethical design**: No autonomous decision-making

This satisfies **Scenario 3** requirements with both adaptive and manual routine workflows.
