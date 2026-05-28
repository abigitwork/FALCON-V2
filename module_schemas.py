# FALCON Module Schemas & Validation
# Flight Analytics for Live Condition Optimization & Navigation

import os
import sys
import logging
import copy

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

SCHEMAS = {
    "health": {
        "health_score": 100.0,
        "failure_probability": 0.0,
        "alert_state": "NORMAL",
        "failure_type": "Healthy",
        "remaining_controllability": 100.0,
        "anomalies": {},
        "telemetry": {},
        "module_version": "unknown",
        "status": "OFFLINE"
    },
    "decision": {
        "action": "STUB",
        "landing_zone": None,
        "zone_type": "unknown",
        "confidence": 0.0,
        "reason": "Decision Engine offline.",
        "module_version": "1.0.0",
        "status": "OFFLINE"
    },
    "vision": {
        "obstacles": [],
        "safe_zones": [],
        "frame_b64": None,
        "humans_detected": False,
        "water_detected": False,
        "recommended_zone": None,
        "module_version": "unknown",
        "status": "OFFLINE"
    },
    "flight": {
        "mode": "STUB",
        "position": {"x": 0.0, "y": 0.0, "z": 0.0},
        "target": None,
        "progress": 0.0,
        "velocity": {"vx": 0.0, "vy": 0.0, "vz": 0.0},
        "xbox_active": False,
        "module_version": "1.0.0",
        "status": "OFFLINE"
    }
}

def validate_and_fill(response_dict, module_name):
    """
    Validates a response dictionary against the defined schema for the module.
    Fills in missing keys with default values and logs warnings for any missing fields.
    Never raises KeyError.
    """
    if module_name not in SCHEMAS:
        logging.warning(f"Unknown module name for schema validation: {module_name}")
        return response_dict if isinstance(response_dict, dict) else {}

    schema = SCHEMAS[module_name]

    if not isinstance(response_dict, dict):
        logging.warning(f"Response for module '{module_name}' is not a dictionary. Using entire default schema.")
        return copy.deepcopy(schema)

    filled = copy.deepcopy(response_dict)

    def _fill_recursive(tgt, ref, path=""):
        for key, default_val in ref.items():
            full_path = f"{path}.{key}" if path else key
            if key not in tgt:
                tgt[key] = copy.deepcopy(default_val)
                logging.warning(f"module missing key {full_path}, using default")
            elif isinstance(default_val, dict):
                if isinstance(tgt[key], dict):
                    _fill_recursive(tgt[key], default_val, full_path)
                else:
                    logging.warning(f"module key type mismatch at {full_path}, using default dict")
                    tgt[key] = copy.deepcopy(default_val)

    _fill_recursive(filled, schema)
    return filled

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
    # Self-test schemas validation
    print("Testing module_schemas.py...")
    test_health_response = {
        "health_score": 92.5,
        "alert_state": "WARNING",
        "telemetry": {"battery_voltage": 14.5}
    }
    
    sanitized = validate_and_fill(test_health_response, "health")
    print("\nSanitized Health State:")
    print("Health Score:", sanitized["health_score"])
    print("Failure Prob (Filled):", sanitized["failure_probability"])
    print("Status (Filled):", sanitized["status"])
    print("Telemetry:", sanitized["telemetry"])
    log_change(
        filename="module_schemas.py",
        change_title="Module schemas verified",
        what_changed="Validated response keys and filled default fallback parameters",
        why="Prevent UI or controller crashes when modules send invalid/missing keys"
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
