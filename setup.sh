#!/bin/bash

# Install Python if not present
if ! command -v python3 &> /dev/null; then
    echo "Installing Python3..."
    # For Ubuntu/Debian
    sudo apt update && sudo apt install -y python3 python3-pip
fi

# Install dependencies
pip3 install -r requirements.txt

echo "Setup complete."