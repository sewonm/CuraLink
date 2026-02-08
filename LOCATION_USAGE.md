# Location & Navigation - Complete Usage Guide

## ✅ What's Working Now

The location system is fully functional with:
- ✅ **Interactive map dashboard** with Leaflet (free, no API key!)
- ✅ **Real-time location tracking** showing home & current position
- ✅ **Voice-activated navigation** ("kira, I'm lost")
- ✅ **Conversational location queries** ("where am I?")
- ✅ **Auto-offers to guide home** when you're far away
- ✅ **Free OpenRouteService API** (2,500 requests/day)

## 🚀 Quick Setup

### 1. Install OpenRouteService

```bash
pip install openrouteservice
```

### 2. Get FREE API Key

1. Visit: https://openrouteservice.org/dev/#/signup
2. Create free account (no credit card!)
3. Verify email
4. Copy API key from dashboard

### 3. Add to .env

```bash
echo "OPENROUTESERVICE_KEY=your_free_api_key_here" >> .env
```

### 4. Set Home Location

**Start caregiver UI**:
```bash
python caregiver_ui.py
```

**Open browser**: http://localhost:8000/location

**Enter home address** and click "Set Home Location"

### 5. Test!

**Start voice system**:
```bash
python unified_vision_conversational.py --source webcam --index 0
```

**Try these commands**:
- "kira, where am I?" → Shows location + offers navigation if far from home
- "kira, I'm lost" → Starts turn-by-turn navigation
- "kira, take me home" → Starts navigation

## 🗺️ Dashboard Features

### Location Page (http://localhost:8000/location)

**Interactive Map**:
- 🏠 **Green marker** = Home location
- 📍 **Blue marker** = Current location
- **Blue dotted line** = Distance between them
- **Auto-refresh** every 30 seconds

**Status Cards**:
- Home Location (set/not set)
- Current Location (tracked/unknown)
- Distance to Home (meters or kilometers)

**Features**:
- Set home by address (geocodes automatically)
- View both locations on map
- See real-time distance
- Navigation status indicator

## 🗣️ Voice Commands

### Ask Where You Are

**Say**: "kira, where am I?"

**System response** (example):
> "I can see your GPS location. You're about 500 meters from home. Would you like me to guide you home? Just say 'take me home'."

**What it does**:
- Gets current location (GPS or IP-based)
- Calculates distance to home
- Describes visual surroundings (what camera sees)
- Offers navigation if >100m from home

### Start Navigation

**Say any of**:
- "kira, I'm lost"
- "kira, take me home"
- "kira, help me get back"
- "kira, guide me home"

**System response** (example):
> "Okay, I'll guide you home. You're about 500 meters away. In 50 meters, turn right onto Main Street."

**What happens**:
1. Gets current location
2. Calculates walking route via OpenRouteService
3. Speaks first turn-by-turn instruction
4. Continues guiding until you arrive home
5. Says "You've arrived home!" when within 20 meters

### Get Next Direction

**During navigation, say**:
- "kira, where do I go?"
- "kira, what's next?"
- "kira, repeat that"

**System**: Repeats current instruction or gives next step

### Stop Navigation

**Say**: "kira, stop navigation"

**System**: "Navigation stopped. Let me know if you need help getting home."

## 📱 How Location Works

### Current Location Detection

**Method 1: GPS (Best)**
- If device has GPS, uses exact coordinates
- Most accurate (within 5-10 meters)
- Requires location permission

**Method 2: IP-based Fallback**
- Uses IP address to estimate location
- Less accurate (city-level, ~1-5 km radius)
- Works without GPS
- Automatic fallback

**Setting Current Location**:
```python
# Automatically done by system when you ask "where am I?"
# Or manually via dashboard (for testing)
```

### Home Location Setup

**Required for navigation!**

**Option A: Via Dashboard** (Recommended)
1. Go to http://localhost:8000/location
2. Enter: "123 Main St, San Francisco, CA 94102"
3. Click "Set Home Location"
4. System geocodes address to exact coordinates

**Option B: Programmatically**
```python
from location_navigator import get_navigator

nav = get_navigator()
nav.set_home_from_address("123 Main St, San Francisco, CA")
```

## 🎯 Complete Workflow Example

### Scenario: Patient Goes for Walk and Gets Disoriented

**1. Patient asks location**:
```
Patient: "kira, where am I?"
```

**2. System checks GPS and responds**:
```
Kira: "I can see your GPS location. You're about 800 meters from home.
       Would you like me to guide you home? Just say 'take me home'."
```

**3. Patient confirms**:
```
Patient: "kira, yes, take me home"
```

**4. Navigation starts**:
```
Kira: "Okay, I'll guide you home. You're about 800 meters away.
       In 100 meters, turn left onto Oak Street."
```

**5. Patient walks, system updates automatically**:
```
Kira: "In 20 meters, turn right onto Maple Avenue."
```

**6. Continue until arrival**:
```
Kira: "In 50 meters, your home will be on the left."
...
Kira: "You've arrived home! Welcome back."
```

## 🔧 Configuration

### Arrival Threshold

**File**: [location_navigator.py:136](location_navigator.py#L136)

```python
ARRIVAL_THRESHOLD = 20  # Within 20 meters = arrived
```

Adjust if too strict/loose:
- **10 meters**: Very precise (may not trigger if GPS inaccurate)
- **20 meters**: Default (good balance)
- **50 meters**: Loose (triggers sooner)

### Distance to Offer Navigation

**File**: [unified_vision_conversational.py:200](unified_vision_conversational.py#L200)

```python
if distance > 100:  # Offer navigation if >100m from home
    location_info.append("Would you like me to guide you home?")
```

Adjust threshold:
- **50 meters**: Offer sooner
- **100 meters**: Default
- **200 meters**: Only when quite far

### Map Auto-Refresh

**File**: [templates/location.html:423](templates/location.html#L423)

```javascript
setTimeout(function() {
    window.location.reload();
}, 30000);  // 30 seconds
```

Change to:
- `10000` = 10 seconds (more frequent updates)
- `60000` = 60 seconds (less battery drain)

## 🗺️ Map Features

### Using Leaflet (Free!)

- **No API key needed**
- **OpenStreetMap tiles** (free, open-source)
- **Fast loading**
- **Mobile-friendly**

### Custom Markers

- 🏠 **Home**: Green circle with house emoji
- 📍 **Current**: Blue circle with pin emoji
- **Line**: Dotted blue line showing distance

### Map Interactions

- **Click markers**: See popup with details
- **Zoom**: Mouse wheel or +/- buttons
- **Pan**: Click and drag
- **Auto-fit**: Shows both markers when available

## 📊 Monitoring

### Caregiver Dashboard

Visit http://localhost:8000/location to see:

**Real-time Status**:
- Where patient currently is (on map)
- Distance from home
- Last location update time
- Navigation active/inactive

**Location History**:
- Stored in `location_config/location_history.json`
- Last 1,000 location points
- Timestamps for each

**View History**:
```python
from location_navigator import get_navigator
import json

nav = get_navigator()
with open(nav.history_file) as f:
    history = json.load(f)

# Show last 10 locations
for loc in history[-10:]:
    print(f"{loc['latitude']}, {loc['longitude']} at {loc['timestamp']}")
```

## 🔍 Troubleshooting

### "Home location not set"

**Problem**: Can't start navigation without home
**Solution**: Set home in dashboard (http://localhost:8000/location)

### "Current location not available"

**Problem**: System can't determine where you are
**Solutions**:
1. Enable device GPS if available
2. System will try IP-based location (less accurate)
3. For testing: Manually set location in dashboard

### Map not loading

**Problem**: Leaflet map shows blank
**Solutions**:
1. Check internet connection (needs to load map tiles)
2. Clear browser cache
3. Check browser console for errors

### Location tab returns error

**Problem**: Fixed! Was a Path vs string issue
**Solution**: Already fixed in caregiver_ui.py (FACE_DB_DIR now uses Path)

### Distance seems wrong

**Problem**: Distance calculation inaccurate
**Possible causes**:
1. **IP-based location**: Only accurate to city level (~1-5km)
2. **GPS drift**: Can vary by 10-50 meters
3. **Old location**: Check last update timestamp

**Solution**:
- Wait for GPS fix (can take 30-60 seconds)
- Move to area with better GPS signal (outdoors, away from buildings)
- Refresh page to force location update

## 💡 Tips for Best Results

### For Caregivers

1. **Set home address accurately**: Use full street address with city, state, ZIP
2. **Test navigation before patient uses**: Walk through workflow yourself
3. **Check map regularly**: Monitor patient location via dashboard
4. **Verify GPS works**: Test on patient's device before deploying

### For Patients

1. **Start indoors**: Say "where am I?" before leaving
2. **Wait for confirmation**: System will say it has your location
3. **Speak clearly**: "Kira, take me home" works best
4. **Follow instructions**: System gives step-by-step guidance
5. **Ask for help**: "Where do I go?" repeats last instruction

### For Developers

1. **Use IP fallback for testing**: Don't need GPS to test
2. **Set test locations**: Manually set home/current for development
3. **Check logs**: Console shows all navigation steps
4. **Monitor API usage**: OpenRouteService dashboard shows request count

## 🆘 Emergency Features

### Lost Person Protocol

If patient hasn't arrived home in expected time:

1. **Check dashboard**: http://localhost:8000/location
2. **View last known location**: Blue marker on map
3. **Check navigation status**: Active/inactive
4. **View location history**: See path taken

**Code to get last location**:
```python
from location_navigator import get_navigator

nav = get_navigator()
if nav.current_location:
    print(f"Last seen at: {nav.current_location.latitude}, {nav.current_location.longitude}")
    print(f"Timestamp: {nav.current_location.timestamp}")
```

### Safety Radius

Add geofencing alert:

```python
# Add to unified_vision_conversational.py
SAFETY_RADIUS = 500  # meters

def check_safety_radius():
    if navigator.get_distance_to_home() > SAFETY_RADIUS:
        # Send alert to caregiver
        print(f"⚠️ ALERT: Patient is {navigator.get_distance_to_home():.0f}m from home!")
```

## 📈 Usage Statistics

Track navigation usage:

```python
import json
from pathlib import Path

history_file = Path("location_config/location_history.json")
with open(history_file) as f:
    history = json.load(f)

# Count locations per day
from datetime import datetime
from collections import Counter

dates = [datetime.fromtimestamp(loc['timestamp']).date() for loc in history]
daily_counts = Counter(dates)

print("Navigation usage by day:")
for date, count in sorted(daily_counts.items()):
    print(f"{date}: {count} location updates")
```

## 🎓 Voice Conversation Examples

### Example 1: Short Distance

```
Patient: "Kira, where am I?"
Kira: "I can see your GPS location. You're about 50 meters from home. You're very close!"

Patient: "Kira, take me home anyway"
Kira: "Okay, I'll guide you home. You're about 50 meters away. Continue straight ahead for 40 meters, then your home will be on the right."
[walking...]
Kira: "You've arrived home! Welcome back."
```

### Example 2: Longer Distance

```
Patient: "Kira, I'm lost"
Kira: "Okay, I'll guide you home. You're about 1.2 kilometers away. In 100 meters, turn left onto Main Street."
[walking...]
Kira: "In 50 meters, turn right onto Oak Avenue."
[walking...]
Kira: "In 200 meters, turn left onto Maple Drive."
[walking...]
Kira: "Continue straight for 400 meters."
[walking...]
Kira: "In 100 meters, your home will be on the left."
[walking...]
Kira: "You've arrived home! Welcome back."
```

### Example 3: At Home

```
Patient: "Kira, where am I?"
Kira: "I can see your GPS location. You're at home right now."
```

### Example 4: Home Not Set

```
Patient: "Kira, take me home"
Kira: "I'm sorry, but your home location hasn't been set yet. Please ask your caregiver to set your home address in the dashboard."
```

## 🎉 Success Criteria

Your location system is working perfectly when:

- ✅ Dashboard shows map with markers
- ✅ "Where am I?" returns distance to home
- ✅ "Take me home" starts navigation
- ✅ Turn-by-turn instructions are clear
- ✅ System says "arrived" when you reach home
- ✅ Map auto-refreshes showing current position
- ✅ No errors in console or browser

## 📞 Support

**Issues?**
1. Check console output for errors
2. Verify OPENROUTESERVICE_KEY in .env
3. Confirm home location is set
4. Test with known working locations

**Questions?**
- See [NAVIGATION_SETUP.md](NAVIGATION_SETUP.md) for setup
- See [OPENROUTESERVICE_MIGRATION.md](OPENROUTESERVICE_MIGRATION.md) for API details
- Check OpenRouteService docs: https://openrouteservice.org/dev/#/api-docs

---

**Your Kira assistant now has complete location awareness and turn-by-turn navigation!** 🎉
