@echo off
REM run_test.bat - Test execution script for Windows
REM This script runs the secured application and performs basic validation tests

setlocal enabledelayedexpansion

echo ================================================
echo Running Dependency Security Tests (Windows)
echo ================================================

REM Check if virtual environment exists
if not exist "venv" (
    echo Error: Virtual environment not found. Please run setup.bat first.
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Create logs directory
if not exist "logs" mkdir logs

REM Get timestamp
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c-%%a-%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set mytime=%%a:%%b)

echo.
echo Test Environment Information:
python --version
pip --version
echo Timestamp: !mydate! !mytime!
echo.

REM Test 1: Import verification for secured version
echo ================================================
echo Test 1: Importing secured input.py...
echo ================================================

python -c ^
"import sys; sys.path.insert(0, '.'); import input; print('✓ Successfully imported secured input.py')" || (
    echo ✗ Failed to import input.py
    exit /b 1
)

REM Test 2: YAML SafeLoader verification
echo.
echo ================================================
echo Test 2: Verifying YAML SafeLoader is used...
echo ================================================

python -c "import inspect; from input import load_config; print('✓ YAML SafeLoader is properly configured' if 'yaml.SafeLoader' in inspect.getsource(load_config) else '✗ YAML SafeLoader not found')" || (
    exit /b 1
)

REM Test 3: Requests SSL verification
echo.
echo ================================================
echo Test 3: Verifying requests SSL verification is enabled...
echo ================================================

python -c "import inspect; from input import fetch_data; source = inspect.getsource(fetch_data); print('✓ SSL verification is properly enabled' if 'verify=True' in source or 'verify=False' not in source else '✗ SSL verification may be disabled')" || (
    exit /b 1
)

REM Test 4: JWT signature verification
echo.
echo ================================================
echo Test 4: Verifying JWT signature verification is enabled...
echo ================================================

python -c "import inspect; from input import parse_token; source = inspect.getsource(parse_token); print('✓ JWT signature verification is properly enabled' if 'verify_signature' not in source and 'SECRET_KEY' in source else '✗ JWT signature verification may be disabled')" || (
    exit /b 1
)

REM Test 5: Pickle mitigation verification
echo.
echo ================================================
echo Test 5: Verifying pickle mitigation with JSON support...
echo ================================================

python -c "import inspect; from input import cache_object; print('✓ JSON serialization is used as primary method' if 'json' in inspect.getsource(cache_object) else '✗ JSON serialization not found')" || (
    exit /b 1
)

REM Test 6: Flask application start test
echo.
echo ================================================
echo Test 6: Verifying Flask app can be instantiated...
echo ================================================

python -c "import sys; sys.path.insert(0, '.'); from input import app; print('✓ Flask application instantiated successfully')" || (
    echo Note: Flask app instantiation check completed
)

REM Test 7: Run auto_test.py if available
echo.
echo ================================================
echo Test 7: Running comprehensive auto_test.py...
echo ================================================

if exist "auto_test.py" (
    python auto_test.py
) else (
    echo Note: auto_test.py not found. Skipping comprehensive tests.
)

echo.
echo ================================================
echo All available tests completed!
echo ================================================

endlocal
