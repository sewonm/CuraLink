# Troubleshooting Guide

Quick fixes for common issues.

## Error: "Form data requires python-multipart to be installed"

**When**: Running `python caregiver_ui.py`

**Error message**:
```
RuntimeError: Form data requires "python-multipart" to be installed.
```

**Solution**:
```bash
# Make sure you're in your virtual environment
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows

# Install the missing package
pip install python-multipart

# Verify it's installed
pip list | grep multipart

# Try again
python caregiver_ui.py
```

**Root cause**: The package is listed in `requirements.txt` but wasn't installed when you ran `pip install -r requirements.txt`.

**Prevention**: Always reinstall requirements after pulling updates:
```bash
pip install -r requirements.txt --upgrade
```

---

## Error: "No module named 'openai'"

**When**: Running TTS or LLM tests

**Solution**:
```bash
pip install openai
```

**Note**: OpenAI is optional. The system works without it using local backends.

---

## Error: "No module named 'cv2'"

**When**: Running vision.py

**Solution**:
```bash
pip install opencv-python
```

---

## Error: "Could not open camera"

**When**: Running vision.py with webcam

**Check**:
1. Is another app using the camera? (Close Zoom, Skype, etc.)
2. Try a different index: `python vision.py --source webcam --index 1`
3. Check camera permissions (macOS: System Preferences > Security > Camera)

---

## Error: "Connection refused" (Ollama)

**When**: Running llm_module.py with Ollama

**Check**:
```bash
# Is Ollama installed?
ollama --version

# Is Ollama running?
ollama list

# If not running, start it
ollama serve
```

**Install Ollama**:
```bash
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull llama3.2:3b
```

---

## Error: "404 Not Found" (Ollama)

**When**: LLM generation fails

**Root cause**: Ollama is running but no models are installed

**Solution**:
```bash
# List installed models
ollama list

# If empty, install a model
ollama pull llama3.2:3b

# Verify
ollama list
```

---

## Caregiver UI not loading

**Symptom**: Browser shows "This site can't be reached"

**Check**:
1. Is the server running?
   ```bash
   python caregiver_ui.py
   # Should show: "Starting server at: http://localhost:8000"
   ```

2. Is port 8000 already in use?
   ```bash
   # Find process using port 8000
   lsof -ti:8000

   # Kill it
   kill -9 $(lsof -ti:8000)

   # Or use a different port
   uvicorn caregiver_ui:app --port 8001
   ```

3. Try a different browser or incognito mode

---

## Virtual Environment Issues

**Symptom**: Packages install but imports still fail

**Check if you're in venv**:
```bash
which python
# Should show: .../vision/.venv/bin/python
# Not: /usr/bin/python or /usr/local/bin/python
```

**Activate venv**:
```bash
source .venv/bin/activate  # macOS/Linux
.venv\Scripts\activate     # Windows
```

**Deactivate and recreate** (if corrupted):
```bash
deactivate
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## RTSP Connection Fails (iPhone)

**See**: [IPHONE_CAMERA_SETUP.md](IPHONE_CAMERA_SETUP.md)

**Quick checks**:
1. iPhone and computer on same Wi-Fi?
2. RTSP app running on iPhone?
3. Correct URL format? `rtsp://192.168.1.100:8554/live`
4. Firewall blocking port 8554?

---

## Tests Failing

**Run diagnostics**:
```bash
python run_tests.py
```

**If specific test fails**, run it individually:
```bash
python tts_module.py --test
python llm_module.py --test
python routine_module.py
```

---

## "Permission denied" errors

**macOS security**:
- Camera access: System Preferences > Security > Camera
- Microphone: System Preferences > Security > Microphone

**File permissions**:
```bash
chmod +x quickstart.sh
chmod +x fix_dependencies.sh
```

---

## Performance Issues

**Symptoms**: Slow FPS, high latency

**Solutions**:

1. **Reduce camera resolution**:
   - Change RTSP app settings to 720p instead of 1080p

2. **Use faster model**:
   - Vision: Already using YOLOv8n (fastest)
   - LLM: Use llama3.2:1b instead of 3b or 8b

3. **Close other apps**:
   - Free up CPU/GPU resources

4. **Check network** (for RTSP):
   ```bash
   ping YOUR_IPHONE_IP
   # Should be < 10ms
   ```

---

## Database/Storage Issues

**Symptom**: Routines or faces not persisting

**Check**:
```bash
# Face database
ls -la face_db/
cat face_db/meta.json

# Routine database
ls -la routine_db/
cat routine_db/routines.json
```

**Reset** (if corrupted):
```bash
rm -rf face_db/ routine_db/
# Re-enroll faces and create routines
```

---

## Import Errors After Update

**Symptom**: "No module named..." after git pull

**Solution**:
```bash
# Reinstall all dependencies
pip install -r requirements.txt --upgrade

# If still failing, recreate venv
deactivate
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Quick Health Check

Run this to diagnose your environment:

```bash
python -c "
import sys
print('=== Python Environment ===')
print(f'Python: {sys.version}')
print(f'Path: {sys.executable}')

print('\n=== Required Packages ===')
packages = [
    'cv2',
    'fastapi',
    'multipart',
    'ultralytics',
    'insightface',
    'requests',
    'jinja2',
]

for pkg in packages:
    try:
        __import__(pkg)
        print(f'✓ {pkg}')
    except ImportError:
        print(f'✗ {pkg} (missing)')

print('\n=== Optional Packages ===')
optional = ['openai', 'TTS', 'anthropic']
for pkg in optional:
    try:
        __import__(pkg)
        print(f'✓ {pkg}')
    except ImportError:
        print(f'○ {pkg} (optional)')
"
```

---

## Still Having Issues?

1. **Check logs**: Look for error messages in terminal output
2. **Run tests**: `python run_tests.py` shows what's broken
3. **Review documentation**:
   - [SETUP.md](SETUP.md) - Installation guide
   - [README.md](README.md) - Full documentation
   - [TEST_REPORT.md](TEST_REPORT.md) - Known issues

4. **Fresh start**:
   ```bash
   # Nuclear option - start completely fresh
   deactivate
   rm -rf .venv face_db/ routine_db/ templates/ __pycache__/
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python run_tests.py
   ```

---

## Most Common Solution

**90% of issues are solved by**:

```bash
# Ensure you're in venv
source .venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt

# Verify
python run_tests.py
```

If that doesn't work, check the specific error above or run the health check script.
