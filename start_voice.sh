#!/bin/bash
# Start Voice Navigation System

echo "🎤 Starting Kira Voice System..."
echo ""

# Activate venv and run
.venv/bin/python unified_vision_conversational.py --source webcam --index 0
