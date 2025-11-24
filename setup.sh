#!/bin/bash

# FCCU Course Seat Monitor - Setup Script
# This script helps you get started quickly

set -e  # Exit on error

echo "=================================="
echo "FCCU Course Seat Monitor - Setup"
echo "=================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✅ Python found: $(python3 --version)"
echo ""

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "✅ Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "📦 Upgrading pip..."
pip install --upgrade pip --quiet

# Install dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt --quiet

# Install Playwright browsers
echo "🌐 Installing Playwright browsers (this may take a few minutes)..."
playwright install chromium

echo ""
echo "=================================="
echo "✅ Installation Complete!"
echo "=================================="
echo ""

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  WARNING: .env file not found!"
    echo ""
    echo "To complete setup:"
    echo "1. Copy .env.example to .env:"
    echo "   cp .env.example .env"
    echo ""
    echo "2. Edit .env and add your email credentials"
    echo ""
    echo "3. For Gmail users, generate an App Password:"
    echo "   https://myaccount.google.com/apppasswords"
    echo ""
else
    echo "✅ .env file exists"
    echo ""

    # Check if SMTP credentials are set
    if grep -q "your-email@gmail.com" .env 2>/dev/null; then
        echo "⚠️  Please edit .env file and add your actual email credentials"
        echo ""
    else
        echo "✅ Email configuration appears to be set"
        echo ""
    fi
fi

echo "=================================="
echo "Next Steps:"
echo "=================================="
echo ""
echo "1. Activate the virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "2. Configure your .env file (if not done already):"
echo "   nano .env    # or use your preferred editor"
echo ""
echo "3. Start the application:"
echo "   streamlit run app.py"
echo ""
echo "4. Open your browser to:"
echo "   http://localhost:8501"
echo ""
echo "=================================="
echo ""

# Test imports
echo "🧪 Testing imports..."
python3 -c "
import streamlit
import playwright
from bs4 import BeautifulSoup
print('✅ All required modules can be imported')
" || echo "❌ Import test failed"

echo ""
echo "For more information, see README.md"
echo ""
