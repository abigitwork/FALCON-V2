# FALCON Configuration Engine
# Flight Analytics for Live Condition Optimization & Navigation

import os
import sys

# Enforce local HuggingFace model cache inside project directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "lstm_health_model.pth")
YOLO_PATH = os.path.join(BASE_DIR, "yolov8n.pt")
LOG_PATH = os.path.join(BASE_DIR, "FALCON_devlog.md")
REPORT_PATH = os.path.join(BASE_DIR, "FALCON_project_report.md")

_models_cache = os.path.join(BASE_DIR, "models_cache")
os.environ["TRANSFORMERS_CACHE"] = _models_cache
os.environ["HF_HOME"] = _models_cache

# Load .env if exists relative to BASE_DIR, else use defaults
_env_path = os.path.join(BASE_DIR, ".env")
if os.path.exists(_env_path):
    with open(_env_path, "r", encoding="utf-8") as f:
        from dotenv import dotenv_values
        _env = dotenv_values(stream=f)
else:
    _env = {}

def _get(key, default):
    return _env.get(key, os.getenv(key, default))

AIRSIM_ENVIRONMENTS = {
    "Blocks": {
        "description": "Simple blocks - lightweight dev testing",
        "exe_name": "Blocks.exe",
        "size_mb": 247,
        "has_obstacles": False,
        "has_water": False,
        "has_terrain": False,
        "cv_quality": "low",
        "recommended_for": "sensor testing"
    },
    "AirSimNH": {
        "description": "Suburban neighborhood - houses roads trees",
        "exe_name": "AirSimNH.exe",
        "size_mb": 1590,
        "has_obstacles": True,
        "has_water": False,
        "has_terrain": False,
        "cv_quality": "high",
        "recommended_for": "full system demo"
    },
    "CityEnviron": {
        "description": "Full city - buildings vehicles roads",
        "exe_name": "CityEnviron.exe",
        "size_mb": 2780,
        "has_obstacles": True,
        "has_water": False,
        "has_terrain": False,
        "cv_quality": "very high",
        "recommended_for": "final presentation"
    },
    "AbandonedPark": {
        "description": "Outdoor park - trees structures open sky",
        "exe_name": "AbandonedPark.exe",
        "size_mb": 1180,
        "has_obstacles": True,
        "has_water": False,
        "has_terrain": True,
        "cv_quality": "medium",
        "recommended_for": "GPS fault testing"
    },
    "Coastline": {
        "description": "Coastline - water and land mixed",
        "exe_name": "Coastline.exe",
        "size_mb": 884,
        "has_obstacles": False,
        "has_water": True,
        "has_terrain": True,
        "cv_quality": "medium",
        "recommended_for": "water avoidance testing"
    },
    "LandscapeMountains": {
        "description": "Mountain terrain - uneven altitude",
        "exe_name": "LandscapeMountains.exe",
        "size_mb": 716,
        "has_obstacles": False,
        "has_water": False,
        "has_terrain": True,
        "cv_quality": "low",
        "recommended_for": "Kalman filter stress test"
    },
    "Africa": {
        "description": "Open savanna - minimal obstacles",
        "exe_name": "Africa.exe",
        "size_mb": 679,
        "has_obstacles": False,
        "has_water": False,
        "has_terrain": True,
        "cv_quality": "low",
        "recommended_for": "basic flight testing"
    },
}

ACTIVE_ENVIRONMENT = _get("AIRSIM_ENV", "AirSimNH")

HOST = _get("FALCON_HOST", "127.0.0.1")

# Update MODULE_APIS to use HOST variable
MODULE_APIS = {
    "health":   {"url": f"http://{HOST}:8000/health",
                 "owner": "Arjun",  "color": "blue"},
    "decision": {"url": f"http://{HOST}:8001/decision",
                 "owner": "Sruthy", "color": "green"},
    "vision":   {"url": f"http://{HOST}:8002/vision",
                 "owner": "Abi",    "color": "purple"},
    "flight":   {"url": f"http://{HOST}:8003/flight",
                 "owner": "Sijadh", "color": "amber"},
}

POLL_RATE_HZ = 10
RETRY_INTERVAL_S = 5.0
REQUEST_TIMEOUT_S = 0.5

# Expected module versions. A change triggers warnings.
EXPECTED_VERSIONS = {
    "health": "1.0.0",
    "decision": "1.0.0",
    "vision": "1.0.0",
    "flight": "1.0.0"
}

# Safety thresholds
SAFETY_THRESHOLDS = {
    "MIN_BATTERY_VOLTAGE_LOW": 14.2,
    "MIN_BATTERY_VOLTAGE_CRIT": 13.5,
    "MAX_GYRO_RATE": 2.0,
    "MAX_STABLE_VIBRATION_VAR": 0.5,
    "CRIT_VIBRATION_VAR": 3.0,
    "MAX_RPM_DIFF_RATIO": 0.35,
}

def log_change(filename, change_title, what_changed, why, status="DONE"):
    import datetime, os
    entry = f"""
## [{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] — {change_title}
**File:** {filename}
**What changed:** {what_changed}
**Why:** {why}
**Status:** {status}
"""
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(entry)
    print(f"[DEVLOG] {change_title} logged.")

if __name__ == "__main__":
    log_change(
        filename="config.py",
        change_title="Config constants loaded",
        what_changed="Loaded module API endpoints and safety thresholds",
        why="Provide configurations for modules and thresholds for anomaly checks"
    )

    # Auto-update FALCON project report
    try:
        from report_updater import update_report_timestamp
        update_report_timestamp()
    except ImportError:
        import sys
        import os
        current = os.path.abspath(__file__)
        while current and current != os.path.dirname(current):
            current = os.path.dirname(current)
            if os.path.exists(os.path.join(current, "report_updater.py")):
                sys.path.append(current)
                try:
                    from report_updater import update_report_timestamp
                    update_report_timestamp()
                except ImportError:
                    pass
                break
