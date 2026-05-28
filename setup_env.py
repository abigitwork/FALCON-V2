import os
import sys
import subprocess
import platform

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def p(*parts):
    try:
        return os.path.join(BASE_DIR, *parts)
    except Exception as e:
        print(f"Path construction error: {e}")
        return os.path.join(*parts)

def setup():
    print("=== FALCON Environment Setup ===")
    
    # Configure local HuggingFace cache folder inside project directory
    models_cache = p("models_cache")
    os.environ["TRANSFORMERS_CACHE"] = models_cache
    os.environ["HF_HOME"] = models_cache
    
    # 1. Check Python version
    version = sys.version_info
    if version.major < 3 or version.minor < 10:
        print(f"ERROR: Need Python 3.10+. Have {version.major}.{version.minor}")
        sys.exit(1)
    if version.minor >= 12:
        print(f"WARNING: Python {version.major}.{version.minor} not fully tested. 3.10 or 3.11 recommended.")
    else:
        print(f"[OK] Python {version.major}.{version.minor} OK")
    
    # 2. Install all dependencies
    print("Installing pre-requisites...")
    subprocess.run([sys.executable, "-m", "pip", 
                   "install", "numpy>=1.24.0", "msgpack-rpc-python", "wheel",
                   "--quiet"], check=True)
    print("Installing airsim...")
    subprocess.run([sys.executable, "-m", "pip", 
                   "install", "airsim",
                   "--quiet", "--no-build-isolation"], check=True)
    print("Installing remaining dependencies...")
    subprocess.run([sys.executable, "-m", "pip", 
                   "install", "-r", p("requirements.txt"),
                   "--quiet", "--no-build-isolation"], check=True)
    print("[OK] Dependencies installed")

    # 3. Verify model weights and auto-download YOLOv8
    print("Verifying model files...")
    
    # Check LSTM weights
    lstm_path = p("lstm_health_model.pth")
    if not os.path.exists(lstm_path) or os.path.getsize(lstm_path) < 10 * 1024:
        print(f"ERROR: {lstm_path} is missing or too small (should be > 10KB).")
        sys.exit(1)
    print("[OK] lstm_health_model.pth verified")
    
    # Check YOLOv8 weights
    yolo_path = p("yolov8n.pt")
    if not os.path.exists(yolo_path) or os.path.getsize(yolo_path) < 5 * 1024 * 1024:
        print("Downloading YOLOv8 weights...")
        try:
            from ultralytics import YOLO
            YOLO("yolov8n.pt")
            print("✓ YOLOv8 weights downloaded")
        except Exception as e:
            print(f"ERROR: Failed to download YOLOv8 weights: {e}")
            sys.exit(1)
    else:
        print("[OK] yolov8n.pt verified")


    # 5. Check all critical files exist
    critical_files = [
        p("health_monitor_api.py"),
        p("master_dashboard.py"), 
        p("integration_bridge.py"),
        p("config.py"),
        p("module_schemas.py"),
        p("fault_injector.py"),
        p("lstm_health_model.pth"),
        p("Visual AI", "vision_server.py")
    ]
    missing = []
    for f in critical_files:
        if not os.path.exists(f):
            missing.append(f)
        else:
            print(f"[OK] Found: {f}")
    
    if missing:
        print("\nMISSING FILES:")
        for f in missing:
            print(f"  ✗ {f}")
        print("Cannot run FALCON. Add missing files.")
        sys.exit(1)
    
    # 6. Update config.py with current machine IP
    import socket
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        print(f"[OK] Machine IP: {local_ip}")
    except:
        local_ip = "127.0.0.1"
    
    # 7. Write .env file for runtime config
    env_content = f"""# FALCON Runtime Config - auto-generated
# Do not edit manually - re-run setup_env.py
FALCON_HOST=127.0.0.1
HEALTH_PORT=8000
DECISION_PORT=8001
VISION_PORT=8002
FLIGHT_PORT=8003
AIRSIM_MODE=live
LOCAL_IP={local_ip}
SETUP_DONE=true
AIRSIM_ENV=AirSimNH
"""
    with open(p(".env"), "w", encoding="utf-8") as f:
        f.write(env_content)
    print("[OK] .env config file created")
    
    print("\n=== Setup Complete! Run run_falcon.bat ===")

if __name__ == "__main__":
    setup()
