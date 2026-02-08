# iPhone Camera Setup Guide

This guide explains how to use your iPhone camera as input for the Alzheimer's Assistant vision pipeline.

## Overview

The vision pipeline now supports multiple camera sources:
- **Local Webcam**: Built-in or USB webcam (default)
- **RTSP Network Stream**: iPhone, Android, or IP camera via network
- **Video File**: Pre-recorded video for demo/testing

## Quick Start

### Option 1: Local Webcam (Easiest)

```bash
python vision.py --source webcam --index 0
```

### Option 2: iPhone via RTSP (Recommended for mobile)

1. Install an RTSP server app on your iPhone
2. Start the RTSP server and note the URL
3. Run the vision pipeline:

```bash
python vision.py --source rtsp --url "rtsp://192.168.1.100:8554/live"
```

### Option 3: Video File (Demo Mode)

```bash
python vision.py --source file --path demo.mp4 --loop --speed 1.0
```

## iPhone RTSP Setup (Detailed)

### Step 1: Choose an RTSP App

**Recommended Apps:**

1. **RTSP Camera** (Free, simple)
   - App Store: Search "RTSP Camera"
   - Good for basic streaming

2. **IP Webcam** (Feature-rich, Android also available)
   - Supports multiple resolutions
   - Battery optimization

3. **Larix Broadcaster** (Professional, free)
   - Low latency
   - Custom encoding settings

### Step 2: Install and Configure

1. Download and install your chosen app
2. Open the app and grant camera permissions
3. Configure settings:
   - **Resolution**: 1280x720 (good balance of quality/performance)
   - **Frame Rate**: 30 FPS
   - **Bitrate**: 2-4 Mbps
   - **Codec**: H.264 (most compatible)

### Step 3: Start RTSP Server

1. Tap "Start Server" or similar button
2. Note the RTSP URL displayed (example: `rtsp://192.168.1.100:8554/live`)
3. Ensure your iPhone and computer are on the same Wi-Fi network

### Step 4: Test Connection

First, test the camera connection:

```bash
python test_camera.py --source rtsp --url "rtsp://YOUR_IPHONE_IP:PORT/live"
```

This will display:
- FPS (frames per second)
- Resolution
- Latency
- Frame drop rate

Press 'q' to quit, 's' to save a screenshot.

### Step 5: Run Vision Pipeline

Once the test is successful, run the full vision pipeline:

```bash
python vision.py --source rtsp --url "rtsp://YOUR_IPHONE_IP:PORT/live"
```

## Network Configuration

### Finding Your iPhone IP Address

**On iPhone:**
1. Open Settings → Wi-Fi
2. Tap the (i) icon next to your connected network
3. Note the IP Address (e.g., 192.168.1.100)

### Firewall Settings

If connection fails:

**macOS:**
```bash
# Allow incoming RTSP connections
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add ffmpeg
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --unblock ffmpeg
```

**Windows:**
- Open Windows Defender Firewall
- Allow Python and OpenCV through firewall

### Port Forwarding (if needed)

Most RTSP apps use port 8554 by default. Ensure this port is not blocked.

## Troubleshooting

### Connection Issues

**Problem**: "Could not connect to RTSP stream"

**Solutions**:
1. Verify iPhone and computer are on same Wi-Fi
2. Check RTSP URL is correct (include `rtsp://` prefix)
3. Ensure RTSP server is running on iPhone
4. Try restarting the RTSP app
5. Check firewall settings

**Problem**: High latency or dropped frames

**Solutions**:
1. Reduce resolution in RTSP app (try 640x480)
2. Lower frame rate to 15-20 FPS
3. Move closer to Wi-Fi router
4. Use 5GHz Wi-Fi instead of 2.4GHz
5. Close other apps on iPhone

**Problem**: "Failed to read N consecutive frames"

The RTSP source will automatically attempt to reconnect with exponential backoff. Check:
1. Network stability
2. iPhone battery (low battery may reduce performance)
3. RTSP app still running

### Performance Optimization

**For Low Latency** (real-time interaction):
- Use 640x480 or 1280x720 resolution
- Set buffer size to 1 (already default)
- Use 5GHz Wi-Fi
- Keep iPhone plugged in

**For High Quality** (better recognition):
- Use 1920x1080 resolution
- Increase bitrate to 4-6 Mbps
- Accept slightly higher latency

## Advanced Configuration

### Custom Reconnect Settings

Edit `camera_source.py` to adjust reconnection behavior:

```python
rtsp_source = RTSPSource(
    url="rtsp://...",
    max_fail_frames=30,      # Frames before reconnect (default: 30)
    initial_backoff=1.0,     # Initial wait time (default: 1s)
    max_backoff=30.0,        # Max wait time (default: 30s)
    backoff_multiplier=2.0   # Backoff increase factor (default: 2x)
)
```

### Network Stream Optimization

For production deployments, consider:

1. **Use wired Ethernet** for desktop (more stable than Wi-Fi)
2. **USB Tethering** to iPhone (lowest latency, most reliable)
3. **Local recording** on iPhone with periodic upload (offline support)

## Alternative: USB Connection

For lowest latency and highest reliability, consider:

1. **Lightning to USB Camera Adapter** + iPhone app that exposes camera as USB device
2. **Continuity Camera** (macOS Ventura+): iPhone as wireless webcam
   - Automatically appears as webcam device
   - Use with `--source webcam --index 1` (or appropriate index)

## Demo Mode (No iPhone Required)

For testing or demonstrations without a live camera:

```bash
# Record a demo video first
python vision.py --source webcam --index 0
# (manually record some scenarios, save with screen recording)

# Then play back
python vision.py --source file --path demo.mp4 --loop --speed 1.0
```

## Production Deployment Recommendations

For actual Alzheimer's care deployment:

1. **Use iPad instead of iPhone**:
   - Larger screen for caregiver UI
   - Can be wall-mounted
   - Better battery life

2. **Hybrid approach**:
   - Local tablet runs vision pipeline
   - Sends events to server (not video)
   - Preserves privacy, reduces bandwidth

3. **Offline-first**:
   - All face recognition on device
   - Server only for caregiver approvals
   - Sync when Wi-Fi available

## Testing Checklist

Before demo/deployment:

- [ ] Test camera connection with `test_camera.py`
- [ ] Verify FPS > 15 (preferably 30)
- [ ] Check latency < 200ms
- [ ] Test face recognition at expected distances (2-6 feet)
- [ ] Verify automatic reconnection works
- [ ] Test with phone screen locked (some apps stop streaming)
- [ ] Check battery usage over 1 hour
- [ ] Test in different lighting conditions

## Support

For issues:
1. Check logs for error messages
2. Test with `test_camera.py` first
3. Try reducing resolution/FPS
4. Verify network connectivity
5. Check iPhone battery and background app refresh settings
