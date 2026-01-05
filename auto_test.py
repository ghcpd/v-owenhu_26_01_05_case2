import os
import platform
import subprocess
import shutil
import datetime
import sys

LOG_FILE = "logs/test_run.log"

def log(message):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {message}\n")

def detect_environment():
    system = platform.system().lower()
    if system == "windows":
        return "windows"
    elif system == "linux":
        # Check if in Docker
        try:
            with open("/proc/1/cgroup", "r") as f:
                if "docker" in f.read():
                    return "docker"
        except:
            pass
        return "linux"
    else:
        return "unknown"

def run_command(command, env_type):
    log(f"Executing command: {command}")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
        log(f"Output: {result.stdout}")
        if result.stderr:
            log(f"Stderr: {result.stderr}")
        log(f"Exit code: {result.returncode}")
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        log("Command timed out")
        return False
    except Exception as e:
        log(f"Error running command: {e}")
        return False

def setup_environment(env_type):
    # Install dependencies
    pip_cmd = "pip" if env_type == "windows" else "pip3"
    return run_command(f"{pip_cmd} install -r requirements.txt", env_type)

def test_file(file_name, env_type):
    if file_name == "input.py":
        # Test the current input.py without copying
        success = False
        if env_type in ["linux", "windows"]:
            script = "run_test.sh" if env_type == "linux" else "run_test.bat"
            success = run_command(script, env_type)
        elif env_type == "docker":
            success = run_command("docker run --rm test-app", env_type)
        status = "TEST PASSED" if success else "TEST FAILED"
        log(f"{status} for {file_name}")
        return success
    else:
        # Backup current input.py
        if os.path.exists("input.py"):
            shutil.move("input.py", "input_temp.py")
        # Copy the test file to input.py
        shutil.copy(file_name, "input.py")
        
        success = False
        if env_type in ["linux", "windows"]:
            script = "run_test.sh" if env_type == "linux" else "run_test.bat"
            success = run_command(script, env_type)
        elif env_type == "docker":
            success = run_command("docker run --rm test-app", env_type)
        
        # Restore
        os.remove("input.py")
        if os.path.exists("input_temp.py"):
            shutil.move("input_temp.py", "input.py")
        
        status = "TEST PASSED" if success else "TEST FAILED"
        log(f"{status} for {file_name}")
        return success

def main():
    env_type = detect_environment()
    log(f"Detected environment: {env_type}")
    
    if not setup_environment(env_type):
        log("Setup failed")
        return
    
    # Test backup
    test_file("input_backup.py", env_type)
    
    # Test secured
    test_file("input.py", env_type)

if __name__ == "__main__":
    main()