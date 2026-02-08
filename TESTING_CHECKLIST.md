# Testing Checklist for iPhone Camera Implementation

## Pre-Testing Setup

### Environment Setup
- [ ] Python 3.8+ installed
- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] OpenCV working (`python -c "import cv2; print(cv2.__version__)"`)
- [ ] InsightFace working (`python -c "from insightface.app import FaceAnalysis"`)
- [ ] YOLO working (`python -c "from ultralytics import YOLO"`)

### iPhone Setup
- [ ] iPhone charged (>50%)
- [ ] RTSP app installed (recommend "RTSP Camera")
- [ ] iPhone and computer on same Wi-Fi network
- [ ] iPhone IP address noted
- [ ] RTSP server started in app
- [ ] RTSP URL noted (e.g., `rtsp://192.168.1.100:8554/live`)

### Network Setup
- [ ] Both devices on same Wi-Fi
- [ ] 5GHz Wi-Fi preferred (lower latency)
- [ ] Firewall allows RTSP port (usually 8554)
- [ ] No VPN active (can interfere)
- [ ] Strong Wi-Fi signal (>50%)

## Unit Tests

### Camera Source Tests

#### Webcam Source
```bash
python test_camera.py --source webcam --index 0
```
- [ ] Camera opens successfully
- [ ] FPS displayed on screen
- [ ] Resolution shown correctly
- [ ] Can save screenshot with 's' key
- [ ] Exits cleanly with 'q' key
- [ ] Final statistics displayed

**Expected Results:**
- FPS: 25-30
- Latency: <50ms
- Drop rate: <1%

#### RTSP Source
```bash
python test_camera.py --source rtsp --url "rtsp://YOUR_IP:8554/live"
```
- [ ] Connects to iPhone successfully
- [ ] Video stream displays
- [ ] FPS metrics shown
- [ ] Stats overlay visible
- [ ] No excessive frame drops

**Expected Results:**
- FPS: 20-30 (depends on network)
- Latency: 100-200ms
- Drop rate: <5%

#### RTSP Reconnection Test
1. Start test_camera.py with RTSP
2. [ ] Connection established
3. [ ] Stop RTSP server on iPhone
4. [ ] Reconnection attempts shown in logs
5. [ ] Restart RTSP server on iPhone
6. [ ] Automatic reconnection successful
7. [ ] Video resumes without manual intervention

**Expected Behavior:**
- Logs show "Attempting reconnect..."
- Backoff time increases (1s, 2s, 4s, 8s...)
- Automatic recovery when server returns

#### Video File Source
```bash
python test_camera.py --source file --path demo.mp4 --loop
```
- [ ] Video file loads
- [ ] Playback starts
- [ ] Loops at end (if --loop specified)
- [ ] FPS matches video FPS
- [ ] No errors on loop restart

## Integration Tests

### Vision Pipeline with Webcam
```bash
python vision.py --source webcam --index 0
```
- [ ] Opens successfully
- [ ] YOLO detects objects
- [ ] Face detection works
- [ ] Bounding boxes drawn correctly
- [ ] FPS counter displays
- [ ] Press 'e' to test enrollment prompt

### Vision Pipeline with iPhone RTSP
```bash
python vision.py --source rtsp --url "rtsp://YOUR_IP:8554/live"
```
- [ ] Connects to iPhone
- [ ] Video stream appears
- [ ] Object detection works on stream
- [ ] Face detection works on stream
- [ ] Labels overlay correctly
- [ ] Performance acceptable (>15 FPS processing)

### Face Enrollment Test
1. Start vision.py with any source
2. [ ] Position face clearly in frame
3. [ ] Press 'e' key
4. [ ] System checks for existing identity
5. [ ] Prompt for name appears
6. [ ] Enter test name (e.g., "TestPerson")
7. [ ] Prompt for relationship appears
8. [ ] Enter relationship (e.g., "friend")
9. [ ] "hold still" message appears
10. [ ] 10 frames captured
11. [ ] "Saved: TestPerson (friend)" message
12. [ ] Move away and return
13. [ ] Face recognized with name + relationship

### Face Recognition Accuracy
- [ ] Enrolled face recognized consistently (>90%)
- [ ] Correct name displayed
- [ ] Correct relationship displayed
- [ ] Similarity score reasonable (>0.5)
- [ ] Unknown faces labeled as "Unknown"
- [ ] No false positives (wrong person recognized)

### Object Detection Test
Position these objects in view:
- [ ] Cell phone - detected
- [ ] Cup/bottle - detected
- [ ] Laptop - detected
- [ ] Chair - detected
- [ ] Person - detected
- [ ] Confidence scores >0.35

## Performance Tests

### Latency Test
Using test_camera.py:
- [ ] Read latency <200ms (RTSP) or <50ms (webcam)
- [ ] End-to-end latency acceptable for real-time interaction
- [ ] No noticeable lag between movement and display

### Stability Test
Run for 15 minutes continuously:
- [ ] No crashes
- [ ] No memory leaks (check Activity Monitor/Task Manager)
- [ ] FPS remains stable
- [ ] Drop rate stays low
- [ ] No degradation over time

### Network Stress Test
1. Start with good Wi-Fi
2. [ ] Note baseline FPS
3. [ ] Move iPhone far from router
4. [ ] System handles reduced bandwidth
5. [ ] Reconnects if dropped
6. [ ] Move back to good signal
7. [ ] Performance recovers

### Multiple Enrollment Test
Enroll 3-5 different people:
- [ ] Each enrollment succeeds
- [ ] All faces recognized individually
- [ ] No confusion between similar faces
- [ ] Database grows correctly (check face_db/)

## Error Handling Tests

### Invalid Source Tests

#### Bad Webcam Index
```bash
python vision.py --source webcam --index 99
```
- [ ] Clear error message
- [ ] Suggests checking available devices
- [ ] Exits gracefully

#### Invalid RTSP URL
```bash
python vision.py --source rtsp --url "rtsp://invalid:8554/live"
```
- [ ] Connection timeout handled
- [ ] Reconnection attempts logged
- [ ] User informed of issue

#### Missing File
```bash
python vision.py --source file --path nonexistent.mp4
```
- [ ] Clear error message
- [ ] Indicates file not found
- [ ] Exits gracefully

### Network Failure Simulation
1. Start RTSP stream
2. [ ] Disconnect iPhone from Wi-Fi
3. [ ] Observe reconnection attempts
4. [ ] Reconnect iPhone to Wi-Fi
5. [ ] Verify automatic recovery

## CLI Interface Tests

### Help Text
```bash
python vision.py --help
python test_camera.py --help
```
- [ ] Help displays correctly
- [ ] Examples shown
- [ ] All arguments documented

### Argument Validation
```bash
python vision.py --source rtsp
# (missing --url)
```
- [ ] Error message shown
- [ ] Indicates missing required argument
- [ ] Suggests correct usage

## Documentation Tests

### README Accuracy
- [ ] Quick start works as written
- [ ] Installation instructions correct
- [ ] Examples run successfully
- [ ] No broken links

### iPhone Setup Guide
Follow IPHONE_CAMERA_SETUP.md step-by-step:
- [ ] All steps clear and accurate
- [ ] RTSP app recommendations helpful
- [ ] Network config section useful
- [ ] Troubleshooting section addresses real issues

## Demo Preparation Checklist

### Before Demo
- [ ] iPhone fully charged
- [ ] Backup power bank available
- [ ] Wi-Fi hotspot prepared (backup)
- [ ] Face database pre-populated with demo faces
- [ ] Video file backup prepared
- [ ] All code tested and working
- [ ] Performance acceptable (>15 FPS)

### Demo Script
1. [ ] Show webcam baseline (local)
2. [ ] Switch to iPhone RTSP
3. [ ] Demonstrate face recognition
4. [ ] Enroll a demo volunteer
5. [ ] Show re-recognition
6. [ ] Demonstrate object detection
7. [ ] Show performance metrics

### Backup Plans
- [ ] Video file demo ready (if network fails)
- [ ] Screenshots prepared (if live demo fails)
- [ ] Presentation slides explaining system

## Production Readiness Checklist

### Code Quality
- [x] No syntax errors
- [x] Type hints used
- [x] Docstrings present
- [x] Logging instead of prints
- [ ] Unit tests written
- [ ] Integration tests written
- [ ] Code review completed

### Security
- [ ] Face database encrypted
- [ ] RTSP credentials secured
- [ ] API keys in .env (not committed)
- [ ] Input validation
- [ ] Error messages don't leak sensitive info

### Performance
- [ ] Meets FPS targets (>15 processing)
- [ ] Latency acceptable (<500ms)
- [ ] Memory usage stable (<2GB)
- [ ] CPU usage reasonable (<80%)
- [ ] GPU utilized if available

### Monitoring
- [ ] Logging configured
- [ ] Performance metrics tracked
- [ ] Error reporting setup
- [ ] Alerting configured (future)

### Documentation
- [x] README complete
- [x] Setup guide written
- [x] Architecture documented
- [x] API design specified
- [ ] User manual created
- [ ] Troubleshooting guide tested

## Known Issues / Limitations

Document any issues found during testing:

1. **Issue**: ________________________
   - **Severity**: Low/Medium/High/Critical
   - **Workaround**: ________________________
   - **Fix planned**: Yes/No

2. **Issue**: ________________________
   - **Severity**: Low/Medium/High/Critical
   - **Workaround**: ________________________
   - **Fix planned**: Yes/No

## Sign-off

- [ ] All critical tests passed
- [ ] All medium priority tests passed
- [ ] Known issues documented
- [ ] Demo rehearsed successfully
- [ ] Ready for integration with orchestrator

**Tested by**: ________________________
**Date**: ________________________
**Environment**: ________________________
**iPhone Model**: ________________________
**Network**: ________________________

---

## Quick Test Commands

```bash
# Basic functionality check
python -c "from camera_source import create_camera_source; print('OK')"
python -c "import cv2; from ultralytics import YOLO; print('OK')"

# Webcam quick test
python test_camera.py --source webcam --index 0

# RTSP quick test (replace with your IP)
python test_camera.py --source rtsp --url "rtsp://192.168.1.100:8554/live"

# Full pipeline quick test
python vision.py --source webcam --index 0

# Help text check
python vision.py --help
```

## Performance Baselines

Record your baseline performance for comparison:

**Webcam:**
- FPS: ______
- Latency: ______
- Drop rate: ______

**RTSP (iPhone):**
- FPS: ______
- Latency: ______
- Drop rate: ______
- Distance from router: ______

**Vision Processing:**
- Object detection FPS: ______
- Face recognition FPS: ______
- Combined pipeline FPS: ______
