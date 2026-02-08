#!/bin/bash

# Alzheimer's Assistant Vision Pipeline - Quick Start Script

set -e

echo "=========================================="
echo "Alzheimer's Assistant Vision Pipeline"
echo "Quick Start Setup"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version || { echo "Error: Python 3 not found"; exit 1; }

# Install dependencies
echo ""
echo "Installing dependencies..."
pip3 install -r requirements.txt

# Download models (YOLO will auto-download on first run)
echo ""
echo "Models will be downloaded on first run:"
echo "  - YOLOv8n (~6MB)"
echo "  - InsightFace buffalo_l (~300MB)"

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Usage Examples:"
echo ""
echo "1. Test with webcam:"
echo "   python3 test_camera.py --source webcam --index 0"
echo ""
echo "2. Test with iPhone (RTSP):"
echo "   python3 test_camera.py --source rtsp --url 'rtsp://YOUR_IP:8554/live'"
echo ""
echo "3. Run full vision pipeline with webcam:"
echo "   python3 vision.py --source webcam --index 0"
echo ""
echo "4. Run with iPhone camera:"
echo "   python3 vision.py --source rtsp --url 'rtsp://YOUR_IP:8554/live'"
echo ""
echo "See IPHONE_CAMERA_SETUP.md for detailed iPhone setup instructions."
echo ""
