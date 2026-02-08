# Navigation Guide - Take Me Home Feature

## Overview

The navigation system provides turn-by-turn voice guidance to help Alzheimer's patients find their way home safely. Using Google Maps API and natural conversation, the patient can simply say "take me home" to receive spoken directions.

## Features

✅ **Voice-activated navigation** - "Kira, I'm lost" or "Take me home"
✅ **Turn-by-turn directions** - Walking directions optimized for elderly users
✅ **Continuous guidance** - Stays active until patient arrives home
✅ **System TTS** - Uses native macOS/Linux/Windows voice (better than custom TTS)
✅ **Distance tracking** - Shows distance to home in real-time
✅ **Automatic arrival detection** - Stops navigation when within 20 meters of home
✅ **Caregiver dashboard** - Set home location and monitor navigation status

## Setup

### 1. Install Dependencies

```bash
pip install googlemaps
```

### 2. Get Google Maps API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable the following APIs:
   - **Directions API** (required for routes)
   - **Geocoding API** (required for address lookup)
   - **Geolocation API** (optional, for better location accuracy)
4. Create API credentials → API Key
5. Copy your API key

### 3. Configure Environment

Add to your `.env` file:

```bash
GOOGLE_MAPS_API_KEY=your_api_key_here
```

### 4. Set Home Location

**Option A: Via Dashboard** (Recommended)
1. Open http://localhost:8000/location
2. Enter home address: "123 Main St, San Francisco, CA 94102"
3. Click "Set Home Location"

**Option B: Via Python**
```python
from location_navigator import get_navigator

nav = get_navigator()
nav.set_home_from_address("123 Main St, San Francisco, CA 94102")
```

**Option C: Via Coordinates**
```python
nav.set_home_location(latitude=37.7749, longitude=-122.4194)
```

## Usage

### Voice Commands

| Command | Action |
|---------|--------|
| "Kira, I'm lost" | Start navigation home |
| "Kira, take me home" | Start navigation home |
| "Kira, help me get back" | Start navigation home |
| "Kira, where do I go?" | Get next turn instruction |
| "Kira, stop navigation" | Cancel navigation |

### How It Works

```
1. Patient says: "Kira, I'm lost"
   ↓
2. System gets current location (GPS or IP-based)
   ↓
3. Google Maps calculates walking route
   ↓
4. System speaks first instruction:
   "Okay, I'll guide you home. You're about 500 meters away.
    In 50 meters, turn right onto Main Street."
   ↓
5. As patient walks, system monitors progress
   ↓
6. When approaching turn, system speaks next instruction:
   "In 20 meters, turn left onto Oak Avenue."
   ↓
7. Continues until patient arrives home
   ↓
8. "You've arrived home! Welcome back."
```

### System Behavior

**Location Detection**:
- Primary: Device GPS (if available)
- Fallback: IP-based geolocation (less accurate, ~city-level)

**Navigation Updates**:
- Automatic when patient completes each step
- Manual by asking "where do I go?"

**Arrival Detection**:
- Within 20 meters = arrived
- Within 15 meters of step end = move to next step

**Voice Feedback**:
- Uses system TTS (say command on macOS, espeak on Linux, PowerShell on Windows)
- Natural voice, better than custom TTS
- Clear, simple instructions

## File Structure

```
vision/
├── location_navigator.py          # Main navigation module
├── location_config/                # Configuration directory
│   ├── location.json              # Saved home/current location
│   └── location_history.json      # Location tracking history
├── unified_vision_conversational.py  # Integration with Kira
├── conversational_orchestrator.py    # Added navigation functions
├── caregiver_ui.py                   # Added /location routes
└── templates/
    └── location.html              # Location management page
```

## API Reference

### LocationNavigator

**Main class for navigation functionality**

#### Methods

**`set_home_location(latitude: float, longitude: float)`**
Set home location by coordinates.

**`set_home_from_address(address: str) -> bool`**
Set home location from address string. Returns True if successful.

**`update_current_location(latitude: float, longitude: float)`**
Update current location (for tracking).

**`start_navigation_home() -> bool`**
Start turn-by-turn navigation to home. Returns True if successful.

**`get_current_instruction() -> Optional[NavigationStep]`**
Get current navigation instruction.

**`check_navigation_progress() -> Dict`**
Check progress and get status/next instruction.

**`stop_navigation()`**
Stop active navigation.

**`get_distance_to_home() -> Optional[float]`**
Get distance to home in meters.

**`is_lost(threshold_meters: float = 100) -> bool`**
Check if user is far from home (potentially lost).

#### Properties

**`navigation_active: bool`**
Whether navigation is currently running.

**`home_location: Optional[Location]`**
Home location coordinates.

**`current_location: Optional[Location]`**
Current location coordinates.

### Integration with Conversational System

Navigation is integrated into [unified_vision_conversational.py](unified_vision_conversational.py):

**Handler Functions**:
- `handle_start_navigation_home()` - Lines 196-220
- `handle_get_navigation_status()` - Lines 222-238
- `handle_stop_navigation()` - Lines 240-245

**OpenAI Function Definitions**:
Added to [conversational_orchestrator.py](conversational_orchestrator.py):
- `start_navigation_home` - Lines 100-104
- `get_navigation_status` - Lines 105-109
- `stop_navigation` - Lines 110-114

## Caregiver Dashboard

### Location Page

**URL**: http://localhost:8000/location

**Features**:
- View home location (address + coordinates)
- View current location and last update time
- See distance to home
- Set/update home location
- Clear home location
- Navigation status indicator

**Setting Home Location**:

1. **By Address** (Recommended):
   ```
   Enter: "123 Main St, San Francisco, CA 94102"
   System geocodes to exact coordinates
   Shows formatted address
   ```

2. **By Coordinates**:
   ```
   Latitude: 37.7749
   Longitude: -122.4194
   Direct coordinate entry
   ```

### Navigation Status

**Active Navigation**:
- Shows blue alert: "🧭 Navigation Active"
- Displays current step
- Shows distance remaining

**No Navigation**:
- Shows location status only
- Distance to home (if both locations set)

## Testing

### Test Navigation Without Moving

For development/testing, you can simulate locations:

**Terminal 1 - Caregiver UI**:
```bash
python caregiver_ui.py
```

**Terminal 2 - Set Locations**:
```python
from location_navigator import get_navigator

nav = get_navigator()

# Set home (Stanford University)
nav.set_home_location(37.4275, -122.1697)

# Simulate being 500m away
nav.update_current_location(37.4320, -122.1750)

# Start navigation
nav.start_navigation_home()

# Get instructions
step = nav.get_current_instruction()
print(step.to_speech())
```

**Terminal 3 - Voice System**:
```bash
python unified_vision_conversational.py --source webcam --index 0
```

**Test Voice**:
```
"kira, take me home"
→ Should start navigation

"kira, where do I go?"
→ Should get next instruction
```

### Test with Real Location

1. Set your actual home address in dashboard
2. Go outside (far enough to trigger navigation, >100m)
3. Say "kira, I'm lost"
4. Follow the voice instructions
5. Walk toward home
6. System should update instructions as you progress

## Troubleshooting

### "Home location not set"

**Problem**: Home address hasn't been configured
**Solution**: Go to http://localhost:8000/location and set home address

### "Could not get current location"

**Problem**: Location services not available
**Solutions**:
- Enable device GPS
- Check internet connection (for IP-based fallback)
- Manually update location in dashboard for testing

### "Could not start navigation"

**Possible causes**:
1. **Google Maps API key not set**
   - Check `.env` file has `GOOGLE_MAPS_API_KEY`
   - Verify key is valid

2. **API not enabled**
   - Enable Directions API in Google Cloud Console
   - Enable Geocoding API

3. **API quota exceeded**
   - Check Google Cloud Console quotas
   - Upgrade plan if needed

4. **Invalid location**
   - Check coordinates are valid
   - Ensure both home and current location are set

### "No route found"

**Problem**: Google Maps can't find walking route
**Solutions**:
- Check if locations are too far apart (>100km)
- Verify locations are in areas with roads/paths
- Try setting different location points

### Voice instructions not playing

**Problem**: TTS not working
**Solutions**:
- **macOS**: Check volume, ensure `say` command works
- **Linux**: Install espeak: `sudo apt-get install espeak`
- **Windows**: PowerShell TTS should work by default

## Configuration

### Thresholds

**File**: [location_navigator.py:127-128](location_navigator.py#L127-L128)

```python
ARRIVAL_THRESHOLD = 20  # meters (within this = arrived)
STEP_THRESHOLD = 15     # meters (within this = next step)
```

Adjust these if navigation updates too frequently or not enough.

### Navigation Mode

Currently set to `walking`. To change:

**File**: [location_navigator.py:197](location_navigator.py#L197)

```python
directions = self.gmaps.directions(
    origin=origin,
    destination=destination,
    mode="walking",  # Options: walking, driving, bicycling, transit
    alternatives=False,
    units="metric"
)
```

### Location History

The system tracks location history in `location_config/location_history.json`.

**View history**:
```python
from location_navigator import get_navigator
import json

nav = get_navigator()
with open(nav.history_file) as f:
    history = json.load(f)

# Last 10 locations
for loc in history[-10:]:
    print(f"{loc['latitude']}, {loc['longitude']} at {loc['timestamp']}")
```

## Cost Estimation

### Google Maps API Pricing

**Directions API**:
- $5.00 per 1,000 requests
- First $200/month free (40,000 requests)

**Geocoding API**:
- $5.00 per 1,000 requests
- First $200/month free (40,000 requests)

**Typical usage per month**:
- 1 patient, 2 navigation sessions/day = ~60 requests/month = FREE
- 1 patient, 5 navigation sessions/day = ~150 requests/month = FREE
- 10 patients, 5 sessions/day = ~1,500 requests/month = FREE

The free tier is more than enough for individual or small-scale use!

## Security & Privacy

### Location Data Storage

**Saved locally**:
- `location_config/location.json` - Home and last known location
- `location_config/location_history.json` - Location tracking (last 1,000 points)

**NOT sent to external servers** except:
- Google Maps API (for directions only)
- IP-based geolocation service (fallback only)

### API Key Security

**Best practices**:
1. Never commit `.env` file to git
2. Restrict API key in Google Cloud Console:
   - Add IP restrictions
   - Limit to required APIs only
   - Set daily quotas
3. Rotate keys periodically

### Location Privacy

**Recommendations**:
- Only enable when patient needs navigation
- Clear history periodically if concerned about storage
- Use IP-based location only as fallback (less accurate = more private)

## Advanced Usage

### Custom Location Sources

To integrate with GPS device or smartphone:

```python
from location_navigator import get_navigator

nav = get_navigator()

# Update from GPS device
def on_gps_update(lat, lon):
    nav.update_current_location(lat, lon)

    # Check if navigation active
    if nav.navigation_active:
        progress = nav.check_navigation_progress()
        if "instruction" in progress:
            nav.speak_instruction(progress["instruction"])
```

### Geofencing Alerts

Detect when patient leaves safe zone:

```python
from location_navigator import get_navigator

nav = get_navigator()

# Check distance to home
distance = nav.get_distance_to_home()
if distance and distance > 500:  # 500 meters
    print("⚠️ Patient is far from home!")
    # Send alert to caregiver
```

### Navigation History Analysis

```python
from location_navigator import get_navigator
from pathlib import Path
import json
from datetime import datetime

nav = get_navigator()

# Load history
with open(nav.history_file) as f:
    history = json.load(f)

# Find times patient was >100m from home
alerts = []
for loc in history:
    from location_navigator import Location
    current = Location.from_dict(loc)
    if nav.home_location:
        distance = current.distance_to(nav.home_location)
        if distance > 100:
            time = datetime.fromtimestamp(loc['timestamp'])
            alerts.append((time, distance))

print(f"Found {len(alerts)} times patient was >100m from home")
```

## Future Enhancements

Possible improvements:
- [ ] Smartphone GPS integration
- [ ] Offline maps (download routes in advance)
- [ ] Points of interest ("take me to the pharmacy")
- [ ] Multiple saved locations (home, daughter's house, etc.)
- [ ] SMS alerts to caregiver when patient starts navigation
- [ ] Photo waypoints (recognize landmarks)
- [ ] Panic button ("call for help")
- [ ] Route history visualization
- [ ] Machine learning for common routes

## Support

**Issues?**
- Check console output for error messages
- Verify API key configuration
- Test with known working locations first

**Questions?**
- Review this guide thoroughly
- Check Google Maps API documentation
- Test each component individually

## Complete Example

Here's a full workflow from setup to navigation:

```bash
# 1. Install dependency
pip install googlemaps

# 2. Set environment variable
echo "GOOGLE_MAPS_API_KEY=your_key_here" >> .env

# 3. Start caregiver UI
python caregiver_ui.py

# 4. Open browser and set home
# Go to: http://localhost:8000/location
# Enter: "123 Main St, Your City, State"
# Click: "Set Home Location"

# 5. Start voice system
python unified_vision_conversational.py --source webcam --index 0

# 6. Test navigation (say out loud)
"kira, I'm lost"

# System response:
# "Okay, I'll guide you home. You're about 500 meters away.
#  In 50 meters, turn right onto Main Street."

# 7. Continue walking, system will automatically update

# 8. When you arrive:
# "You've arrived home! Welcome back."
```

That's it! The navigation system is now fully integrated with your Kira assistant.
