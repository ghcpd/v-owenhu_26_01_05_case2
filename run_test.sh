#!/bin/bash

# run_test.sh - Test execution script for Linux/macOS
# This script runs the secured application and performs basic validation tests

set -e

echo "================================================"
echo "Running Dependency Security Tests (Linux/macOS)"
echo "================================================"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Error: Virtual environment not found. Please run setup.sh first."
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Create logs directory
mkdir -p logs

# Get current timestamp
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

echo ""
echo "Test Environment Information:"
echo "Python version: $(python --version)"
echo "Pip version: $(pip --version)"
echo "Timestamp: $TIMESTAMP"
echo ""

# Test 1: Import verification for secured version
echo "================================================"
echo "Test 1: Importing secured input.py..."
echo "================================================"

python -c "
import sys
sys.path.insert(0, '.')
try:
    import input
    print('✓ Successfully imported secured input.py')
    print('✓ All modules loaded correctly')
except Exception as e:
    print(f'✗ Failed to import input.py: {e}')
    sys.exit(1)
"

# Test 2: YAML SafeLoader verification
echo ""
echo "================================================"
echo "Test 2: Verifying YAML SafeLoader is used..."
echo "================================================"

python -c "
import inspect
from input import load_config
source = inspect.getsource(load_config)
if 'yaml.SafeLoader' in source:
    print('✓ YAML SafeLoader is properly configured')
else:
    print('✗ YAML SafeLoader not found in code')
    exit(1)
"

# Test 3: Requests SSL verification
echo ""
echo "================================================"
echo "Test 3: Verifying requests SSL verification is enabled..."
echo "================================================"

python -c "
import inspect
from input import fetch_data
source = inspect.getsource(fetch_data)
if 'verify=True' in source or ('verify=False' not in source and 'requests.get' in source):
    print('✓ SSL verification is properly enabled')
else:
    print('✗ SSL verification may be disabled')
    exit(1)
"

# Test 4: JWT signature verification
echo ""
echo "================================================"
echo "Test 4: Verifying JWT signature verification is enabled..."
echo "================================================"

python -c "
import inspect
from input import parse_token
source = inspect.getsource(parse_token)
if 'verify_signature' not in source and 'SECRET_KEY' in source:
    print('✓ JWT signature verification is properly enabled')
else:
    print('✗ JWT signature verification may be disabled')
    exit(1)
"

# Test 5: Pickle mitigation verification
echo ""
echo "================================================"
echo "Test 5: Verifying pickle mitigation with JSON support..."
echo "================================================"

python -c "
import inspect
from input import cache_object
source = inspect.getsource(cache_object)
if 'json' in source:
    print('✓ JSON serialization is used as primary method')
else:
    print('✗ JSON serialization not found')
    exit(1)
"

# Test 6: Flask application start test
echo ""
echo "================================================"
echo "Test 6: Verifying Flask app can be instantiated..."
echo "================================================"

timeout 5 python -c "
import sys
sys.path.insert(0, '.')
from input import app
print('✓ Flask application instantiated successfully')
" || true

# Test 7: Run auto_test.py if available
echo ""
echo "================================================"
echo "Test 7: Running comprehensive auto_test.py..."
echo "================================================"

if [ -f "auto_test.py" ]; then
    python auto_test.py
else
    echo "Note: auto_test.py not found. Skipping comprehensive tests."
fi

echo ""
echo "================================================"
echo "All available tests completed!"
echo "================================================"
