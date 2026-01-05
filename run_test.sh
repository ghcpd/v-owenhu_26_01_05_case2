#!/bin/bash

# Test import
python3 -c "import yaml, requests, jwt, json, base64; from flask import Flask; print('Dependencies imported successfully')"

# Test running the app briefly
timeout 10 python3 input.py &
PID=$!
sleep 5
if kill -0 $PID 2>/dev/null; then
    echo "App started successfully"
    kill $PID
else
    echo "App failed to start"
    exit 1
fi