# Setup Guide - Quick Start

This guide helps you set up the Alzheimer's Assistant development environment correctly.

## Prerequisites

- Python 3.8+ installed
- macOS, Linux, or Windows

## Step 1: Create Virtual Environment

**Why?** Isolates dependencies from your system Python.

```bash
# Create virtual environment
python3 -m venv .venv

# Activate it
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows
```

**Verify**: You should see `(.venv)` in your terminal prompt.

## Step 2: Install Core Dependencies

```bash
# Upgrade pip first
pip install --upgrade pip

# Install all required packages
pip install -r requirements.txt
```

**Expected output**: All packages install successfully without errors.

## Step 3: Verify Installation

```bash
# Run test suite
python run_tests.py
```

**Expected output**:
```
🎉 All tests passed!
Total: 7/7 tests passed
```

## Common Issues

### Issue 1: "python-multipart" not installed

**Error**:
```
RuntimeError: Form data requires "python-multipart" to be installed.
```

**Fix**:
```bash
# Make sure you're in the venv
source .venv/bin/activate

# Install the missing package
pip install python-multipart

# Or reinstall all requirements
pip install -r requirements.txt
```

### Issue 2: Not in virtual environment

**Symptom**: Packages install to system Python, conflicts occur

**Fix**:
```bash
# Always activate venv first
source .venv/bin/activate

# Verify you're in venv
which python
# Should show: .../vision/.venv/bin/python
```

### Issue 3: "No module named 'cv2'"

**Fix**:
```bash
pip install opencv-python
```

### Issue 4: "No module named 'ultralytics'"

**Fix**:
```bash
pip install ultralytics
```

## Step 4: Test Each Component

### Test Camera

```bash
# Test webcam
python test_camera.py --source webcam --index 0
```

**Expected**: Window opens showing webcam feed with FPS stats.

### Test TTS

```bash
# Test system TTS (works immediately on macOS)
python tts_module.py --backend system --text "Hello world"
```

**Expected**: Audio file generated, location printed.

### Test Caregiver UI

```bash
# Start the web server
python caregiver_ui.py
```

**Expected**:
```
Starting server at: http://localhost:8000
```

Open browser to http://localhost:8000

### Test Vision Pipeline

```bash
# Start with webcam
python vision.py --source webcam --index 0
```

**Expected**: Window showing webcam with object detection overlays.

## Step 5: Install Optional Backends (Recommended)

### Ollama (Local LLM)

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Download Llama model
ollama pull llama3.2:3b

# Test
python llm_module.py --backend ollama --scenario narration
```

### Coqui TTS (Local Voice)

```bash
# Install Coqui
pip install TTS

# Test (first run downloads model ~300MB)
python tts_module.py --backend coqui --text "Hello world"
```

## Step 6: Configuration

### Create .env file

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```bash
# LLM Backend (ollama, openai, anthropic)
LLM_BACKEND=ollama
OLLAMA_MODEL=llama3.2:3b

# TTS Backend (coqui, piper, openai, system)
TTS_BACKEND=system

# API Keys (if using cloud services)
OPENAI_API_KEY=your_key_here
```

## Verification Checklist

Run through this checklist to ensure everything works:

- [ ] Virtual environment activated
- [ ] All packages installed (`pip list | grep fastapi` shows fastapi)
- [ ] Test suite passes (`python run_tests.py`)
- [ ] Camera works (`python test_camera.py --source webcam --index 0`)
- [ ] UI starts (`python caregiver_ui.py`)
- [ ] Vision pipeline runs (`python vision.py`)
- [ ] TTS generates audio (`python tts_module.py --test`)

## Troubleshooting Script

If you encounter issues, run:

```bash
# This checks your environment and suggests fixes
python -c "
import sys
print(f'Python version: {sys.version}')
print(f'Python path: {sys.executable}')

try:
    import cv2
    print('✓ opencv-python installed')
except:
    print('✗ opencv-python missing: pip install opencv-python')

try:
    import fastapi
    print('✓ fastapi installed')
except:
    print('✗ fastapi missing: pip install fastapi')

try:
    from multipart import multipart
    print('✓ python-multipart installed')
except:
    print('✗ python-multipart missing: pip install python-multipart')

try:
    from ultralytics import YOLO
    print('✓ ultralytics installed')
except:
    print('✗ ultralytics missing: pip install ultralytics')

try:
    from insightface.app import FaceAnalysis
    print('✓ insightface installed')
except:
    print('✗ insightface missing: pip install insightface')
"
```

## Quick Commands Reference

```bash
# Activate venv
source .venv/bin/activate

# Install/update dependencies
pip install -r requirements.txt

# Run tests
python run_tests.py

# Start caregiver UI
python caregiver_ui.py

# Start vision pipeline (webcam)
python vision.py --source webcam --index 0

# Start vision pipeline (iPhone)
python vision.py --source rtsp --url "rtsp://YOUR_IP:8554/live"

# Test camera performance
python test_camera.py --source webcam --index 0

# Test TTS
python tts_module.py --test

# Test LLM
python llm_module.py --test

# Test routines
python routine_module.py
```

## Next Steps

After setup is complete:

1. **Enroll test faces**: Run `python vision.py`, press 'e', enter name/relationship
2. **Create test routines**: Open http://localhost:8000, click "New Routine"
3. **Test iPhone camera**: See [IPHONE_CAMERA_SETUP.md](IPHONE_CAMERA_SETUP.md)
4. **Install local backends**: Ollama + Coqui for privacy-preserving operation

## Getting Help

If you encounter issues:

1. Check this guide's "Common Issues" section
2. Run the troubleshooting script above
3. Ensure you're in the virtual environment
4. Check [TEST_REPORT.md](TEST_REPORT.md) for known issues
5. Review error messages carefully - they usually point to missing packages

## Summary

**Minimal setup** (works immediately):
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_tests.py
```

**Full setup** (with local backends):
```bash
# Core
pip install -r requirements.txt

# Ollama
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull llama3.2:3b

# Coqui TTS
pip install TTS

# Verify
python run_tests.py
python llm_module.py --test
python tts_module.py --test
```

You're ready to go! 🎉
