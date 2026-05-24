#!/bin/bash

# ============================================
# Setup Script for Document Chat Assistant
# Tested on Ubuntu 22.04
# ============================================

set -e  # Exit on error

echo "=========================================="
echo "Document Chat Assistant - Setup Script"
echo "=========================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running on Ubuntu
if [ -f /etc/os-release ]; then
    . /etc/os-release
    if [ "$ID" != "ubuntu" ]; then
        echo -e "${YELLOW}Warning: This script is designed for Ubuntu. Your OS: $ID${NC}"
    fi
fi

# Step 1: Update system packages
echo -e "\n${GREEN}[1/6] Updating system packages...${NC}"
sudo apt-get update
sudo apt-get upgrade -y

# Step 2: Install system dependencies
echo -e "\n${GREEN}[2/6] Installing system dependencies...${NC}"
sudo apt-get install -y \
    python3.10 \
    python3.10-venv \
    python3-pip \
    poppler-utils \
    tesseract-ocr \
    tesseract-ocr-ind \
    libreoffice \
    build-essential \
    libffi-dev \
    libssl-dev

# Step 3: Create project directory (if running from different location)
echo -e "\n${GREEN}[3/6] Setting up project directory...${NC}"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"
echo "Project directory: $PROJECT_DIR"

# Step 4: Create virtual environment
echo -e "\n${GREEN}[4/6] Creating virtual environment...${NC}"
if [ -d "venv" ]; then
    echo "Virtual environment already exists. Removing old one..."
    rm -rf venv
fi

python3.10 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip wheel setuptools

# Step 5: Install Python dependencies
echo -e "\n${GREEN}[5/6] Installing Python dependencies...${NC}"
pip install -r requirements.txt

# Step 6: Setup environment file
echo -e "\n${GREEN}[6/6] Setting up environment file...${NC}"
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo -e "${YELLOW}Created .env file from template.${NC}"
    echo -e "${RED}IMPORTANT: Please edit .env and add your OPENAI_API_KEY${NC}"
else
    echo ".env file already exists"
fi

# Create uploads directory (if needed)
mkdir -p uploads

# Print success message
echo -e "\n${GREEN}=========================================="
echo "Setup completed successfully!"
echo "==========================================${NC}"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your OpenAI API key:"
echo "   nano .env"
echo ""
echo "2. Activate the virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "3. Run the application:"
echo "   streamlit run app.py"
echo ""
echo "The app will be available at: http://localhost:8501"
echo ""
echo -e "${YELLOW}Note: For production deployment, consider using:"
echo "- nginx as reverse proxy"
echo "- systemd service for auto-restart"
echo "- SSL certificate for HTTPS${NC}"
