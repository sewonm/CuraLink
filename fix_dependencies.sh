#!/bin/bash

# Fix missing dependencies for caregiver UI

echo "Installing missing dependencies..."

# Check if in virtual environment
if [[ -z "$VIRTUAL_ENV" ]]; then
    echo "⚠️  Not in virtual environment"
    echo "Activate your venv first:"
    echo "  source .venv/bin/activate"
    exit 1
fi

# Install python-multipart (required for FastAPI forms)
echo "Installing python-multipart..."
pip install python-multipart

echo ""
echo "✓ Dependencies installed!"
echo ""
echo "Now you can run:"
echo "  python caregiver_ui.py"
