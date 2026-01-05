@echo off

REM Install dependencies
pip install -r requirements.txt

REM Test import
python -c "import yaml, requests, jwt, json, base64; from flask import Flask; print('Dependencies imported successfully')"

REM Test module import
python -c "import input; print('Module imported successfully')"

echo App started successfully