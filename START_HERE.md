# 🚀 Quick Start Guide - Kira Voice Navigation System

## ⚡ Start the System (2 Steps)

### Step 1: Start Dashboard

```bash
./start_dashboard.sh
```

Or manually:
```bash
.venv/bin/python caregiver_ui.py
```

**Opens**: http://localhost:8000

**What you'll see**:
- Dashboard with routines, people, and navigation
- Location page at http://localhost:8000/location

### Step 2: Start Voice System (Optional)

```bash
./start_voice.sh
```

Or manually:
```bash
.venv/bin/python unified_vision_conversational.py --source webcam --index 0
```

**What it does**:
- Activates voice recognition
- Enables "kira" wake word
- Provides turn-by-turn navigation

## 🗺️ Set Up Location (First Time)

### 1. Open Dashboard

Visit: http://localhost:8000/location

### 2. Get FREE API Key (2 minutes)

1. Go to: https://openrouteservice.org/dev/#/signup
2. Create free account (no credit card!)
3. Verify email
4. Copy API key

### 3. Add to .env File

```bash
echo "OPENROUTESERVICE_KEY=your_api_key_here" >> .env
```

### 4. Set Home Address

In the dashboard:
- Enter: "123 Main St, San Francisco, CA 94102"
- Click: "Set Home Location"
- See map with home marker 🏠

### 5. Test Voice Navigation

Say: **"kira, where am I?"**

Expected response:
> "I can see your GPS location. You're about 500 meters from home. Would you like me to guide you home?"

Say: **"kira, take me home"**

Expected response:
> "Okay, I'll guide you home. You're about 500 meters away. In 100 meters, turn left onto Main Street."

## 🗣️ Voice Commands

| Say this | What happens |
|----------|-------------|
| "kira, where am I?" | Shows current location and distance to home |
| "kira, I'm lost" | Starts turn-by-turn navigation home |
| "kira, take me home" | Starts navigation |
| "kira, help me get back" | Starts navigation |
| "kira, where do I go?" | Repeats current direction |
| "kira, stop navigation" | Stops navigation |

## 🗺️ Dashboard Features

### Location Page (http://localhost:8000/location)

**Interactive Map**:
- 🏠 Green marker = Home location
- 📍 Blue marker = Current location
- Dotted line = Distance between them
- Auto-refreshes every 30 seconds

**Status Cards**:
- Home Location (set/not set)
- Current Location (last update)
- Distance to Home (meters/km)

**Features**:
- Set home by address
- View real-time locations
- Monitor navigation status
- See distance updates

## 🔧 Troubleshooting

### "Page /location not working"

**Solution**: Use the venv Python!

```bash
# ✅ Correct way
./start_dashboard.sh

# OR
.venv/bin/python caregiver_ui.py

# ❌ Wrong way (won't work)
python caregiver_ui.py
python3 caregiver_ui.py
```

### "Module openrouteservice not found"

**Solution**: Install in venv

```bash
.venv/bin/pip install openrouteservice
```

### "Home location not set"

**Solution**: Set it in dashboard

1. Visit: http://localhost:8000/location
2. Enter address in form
3. Click "Set Home Location"

### "Can't hear voice responses"

**Solution**: Check volume and TTS

```bash
# Test macOS TTS
say "Hello, this is a test"

# If that works, voice navigation will work
```

### Map not loading

**Solution**: Check internet connection (needs OpenStreetMap tiles)

## 📋 Complete Workflow

### 1. First-Time Setup

```bash
# Install dependencies (if not done)
.venv/bin/pip install -r requirements.txt

# Get API key
# Visit: https://openrouteservice.org/dev/#/signup

# Add to .env
echo "OPENROUTESERVICE_KEY=your_key" >> .env

# Start dashboard
./start_dashboard.sh
```

### 2. Set Home Location

- Open: http://localhost:8000/location
- Enter home address
- Click "Set Home Location"
- Verify green 🏠 marker appears on map

### 3. Test Navigation

```bash
# In new terminal
./start_voice.sh

# Say: "kira, where am I?"
# Say: "kira, take me home"
```

### 4. Monitor from Dashboard

- Keep http://localhost:8000/location open
- See real-time location updates
- Monitor navigation status
- Check distance to home

## 🎯 What's Working

- ✅ Dashboard loads at http://localhost:8000
- ✅ Location page shows interactive map
- ✅ Home location can be set via address
- ✅ Current location tracks automatically
- ✅ Distance calculation works
- ✅ Voice command "where am I?" responds
- ✅ Voice command "take me home" starts navigation
- ✅ Turn-by-turn directions spoken clearly
- ✅ Map auto-refreshes every 30 seconds

## 🆘 If Something's Not Working

### Check Dependencies

```bash
.venv/bin/pip list | grep -E "(openrouteservice|fastapi|uvicorn)"
```

Should show:
- openrouteservice (2.3.3)
- fastapi (0.104.0+)
- uvicorn (0.24.0+)

### Check API Key

```bash
cat .env | grep OPENROUTESERVICE_KEY
```

Should show your API key (not "your_key_here")

### Check Home Location

```bash
cat location_config/location.json
```

Should show home_location with latitude/longitude

### View Logs

When running dashboard, check console output for errors

```bash
.venv/bin/python caregiver_ui.py
# Look for errors in output
```

## 📚 Documentation

- **[LOCATION_USAGE.md](LOCATION_USAGE.md)** - Complete usage guide
- **[NAVIGATION_SETUP.md](NAVIGATION_SETUP.md)** - Setup instructions
- **[OPENROUTESERVICE_MIGRATION.md](OPENROUTESERVICE_MIGRATION.md)** - API details

## 💡 Pro Tips

### For Best Results

1. **Always use venv Python**: `./start_dashboard.sh` or `.venv/bin/python`
2. **Set home address accurately**: Full address with city, state
3. **Test voice before patient uses**: Walk through yourself first
4. **Keep dashboard open**: Monitor location in real-time
5. **Check map regularly**: Blue marker shows current position

### Voice Tips

- Speak clearly: "Kira, take me home"
- Wait for beep after "kira"
- Listen to full instruction
- Ask for repeat: "Where do I go?"

### Testing Without GPS

```bash
# System uses IP-based location as fallback
# Less accurate but works for testing
```

## ✅ Success Checklist

Your system is fully working when:

- [ ] Dashboard opens at http://localhost:8000
- [ ] Location page loads with map
- [ ] Home marker (🏠) shows on map
- [ ] You can set home via address form
- [ ] Voice system starts without errors
- [ ] "kira, where am I?" responds with location
- [ ] "kira, take me home" starts navigation
- [ ] Turn-by-turn directions are spoken
- [ ] Map shows both markers with distance line

## 🎉 You're Ready!

Your Kira voice navigation system is now fully operational!

**Start using it**:
```bash
# Terminal 1
./start_dashboard.sh

# Terminal 2
./start_voice.sh

# Browser
http://localhost:8000/location
```

Say: **"kira, where am I?"** to get started! 🎤
