# FALCON Configuration Engine
# Flight Analytics for Live Condition Optimization & Navigation

import os
import sys

# Enforce local HuggingFace model cache inside project directory
_base_dir = os.path.dirname(os.path.abspath(__file__))
_models_cache = os.path.join(_base_dir, "models_cache")
os.environ["TRANSFORMERS_CACHE"] = _models_cache
os.environ["HF_HOME"] = _models_cache

# Load .env if exists, else use defaults
if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        from dotenv import dotenv_values
        _env = dotenv_values(stream=f)
else:
    _env = {}

def _get(key, default):
    return _env.get(key, os.getenv(key, default))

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
    log_path = os.path.join(os.path.dirname(__file__), "FALCON_devlog.md")
    with open(log_path, "a", encoding="utf-8") as f:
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
