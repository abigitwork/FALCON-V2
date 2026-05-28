import os
import sys
import time
import threading
import logging
import requests
import copy
from requests.exceptions import ConnectionError, Timeout, HTTPError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

import config
import module_schemas
from health_monitor_api import HealthMonitor

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

def adapt_vision_response(raw_response: dict) -> dict:
    if not isinstance(raw_response, dict):
        return {}
    
    adapted = {}
    
    # 1. Map detections -> obstacles
    raw_obstacles = raw_response.get("detections", [])
    obstacles = []
    if isinstance(raw_obstacles, list):
        for obs in raw_obstacles:
            if isinstance(obs, dict):
                obstacles.append({
                    "class": obs.get("class", "obstacle"),
                    "confidence": obs.get("confidence", 0.0),
                    "bbox": obs.get("bbox", [0, 0, 0, 0])
                })
    adapted["obstacles"] = obstacles
    
    # 2. Map landing_zones -> safe_zones
    raw_zones = raw_response.get("landing_zones", [])
    safe_zones = []
    if isinstance(raw_zones, list):
        for z in raw_zones:
            if isinstance(z, dict):
                safe_zones.append({
                    "x": z.get("x", 0),
                    "y": z.get("y", 0),
                    "w": z.get("w", 0),
                    "h": z.get("h", 0),
                    "score": z.get("score", 0.0)
                })
    adapted["safe_zones"] = safe_zones
    
    # 3. Map image -> frame_b64
    adapted["frame_b64"] = raw_response.get("image")
    
    # 4. Map person_detected -> humans_detected
    adapted["humans_detected"] = bool(raw_response.get("person_detected", False))
    
    # 5. Map water_detected -> water_detected
    adapted["water_detected"] = bool(raw_response.get("water_detected", False))
    
    # 6. Map best_zone -> recommended_zone
    best_z = raw_response.get("best_zone")
    if isinstance(best_z, dict):
        adapted["recommended_zone"] = {
            "x": best_z.get("x", 0),
            "y": best_z.get("y", 0),
            "w": best_z.get("w", 0),
            "h": best_z.get("h", 0)
        }
    else:
        adapted["recommended_zone"] = None
        
    # 7. Map status and module_version
    adapted["status"] = raw_response.get("status", "OFFLINE")
    adapted["module_version"] = raw_response.get("module_version", "1.0.0")
    
    # 8. Map feed_type
    adapted["feed_type"] = raw_response.get("feed_type", "stub")
    
    return adapted

def check_airsim_live() -> bool:
    try:
        r = requests.get("http://localhost:8000/airsim_status", timeout=1.5)
        return r.json().get("airsim_connected", False)
    except Exception:
        return False

class IntegrationBridge:
    """
    Resilient Integration Bridge for FALCON.
    Runs a background thread polling all module endpoints at POLL_RATE_HZ.
    Provides fallback to stub data when modules are OFFLINE or DEGRADED.
    Supports auto-retry limits and self-healing.
    """
    def __init__(self):
        self.lock = threading.RLock()
        self.running = False
        self.thread = None
        
        self.xbox_active = False
        
        self.airsim_connected = False
        self._airsim_check_last = 0.0
        self._airsim_check_interval = 3.0  # recheck every 3 seconds only
        
        # Initialize thread-safe module states
        self.state = {}
        for name in config.MODULE_APIS:
            self.state[name] = {
                "data": module_schemas.validate_and_fill({}, name),
                "status": "OFFLINE",
                "last_seen": 0.0,
                "last_attempt": 0.0,
                "version": "unknown",
                "retry_count": 0,
                "toast_pending": False
            }

    def start(self):
        """Starts background polling thread."""
        with self.lock:
            if self.running:
                return
            self.running = True
            
        self.thread = threading.Thread(target=self._poll_loop, daemon=True)
        self.thread.start()
        logging.info("FALCON Integration Bridge started.")

    def stop(self):
        """Stops background polling thread."""
        with self.lock:
            if not self.running:
                return
            self.running = False
            
        if self.thread:
            self.thread.join(timeout=2.0)
            
        logging.info("FALCON Integration Bridge stopped.")

    def set_xbox_active(self, active):
        """Updates Xbox controller activity status."""
        with self.lock:
            self.xbox_active = active

    def get_full_state(self):
        """Returns the merged system state containing all modules' data."""
        with self.lock:
            merged = {}
            for name, details in self.state.items():
                merged[name] = copy.deepcopy(details["data"])
            
            # Add metadata
            merged["meta"] = {
                "timestamp": time.time(),
                "xbox_active": self.xbox_active,
                "statuses": {name: self.state[name]["status"] for name in self.state}
            }
            return merged

    def get_module_status(self):
        """Returns connection statuses for all modules."""
        with self.lock:
            return {name: self.state[name]["status"] for name in self.state}

    def get_airsim_connected(self) -> bool:
        with self.lock:
            return self.airsim_connected

    def reset_toast(self, name):
        """Resets the toast pending flag for a module after dashboard handles it."""
        with self.lock:
            if name in self.state:
                self.state[name]["toast_pending"] = False

    def _poll_loop(self):
        dt = 1.0 / config.POLL_RATE_HZ
        while True:
            with self.lock:
                if not self.running:
                    break
                    
            start = time.time()
            try:
                self._poll_step()
            except Exception as e:
                logging.error(f"Exception in bridge polling step: {e}", exc_info=True)
                
            elapsed = time.time() - start
            sleep_time = max(0.005, dt - elapsed)
            time.sleep(sleep_time)

    def _poll_step(self):
        now = time.time()
        if now - self._airsim_check_last >= self._airsim_check_interval:
            self._airsim_check_last = now
            try:
                r = requests.get("http://localhost:8000/airsim_status", timeout=1.0)
                self.airsim_connected = r.json().get("airsim_connected", False)
            except Exception:
                self.airsim_connected = False
        self._poll_live()

    def _update_module_state(self, name, data, target_status):
        new_version = data.get("module_version", "unknown")
        old_version = self.state[name]["version"]
        
        version_changed = False
        if old_version != "unknown" and new_version != old_version:
            version_changed = True
            logging.warning(f"Module '{name}' version changed from {old_version} to {new_version}")

        self.state[name]["data"] = data
        self.state[name]["version"] = new_version
        self.state[name]["last_seen"] = time.time()
        self.state[name]["retry_count"] = 0
        
        if version_changed:
            self.state[name]["status"] = "VERSION_CHANGED"
            self.state[name]["toast_pending"] = True
        else:
            self.state[name]["status"] = target_status

    def _poll_live(self):
        for name in config.MODULE_APIS:
            status = self.state[name]["status"]
            last_attempt = self.state[name]["last_attempt"]
            
            should_poll = True
            if status == "OFFLINE":
                if time.time() - last_attempt < config.RETRY_INTERVAL_S:
                    should_poll = False
                    
            if should_poll:
                self._fetch_module(name)

    def _fetch_module(self, name):
        url = config.MODULE_APIS[name]["url"]
        self.state[name]["last_attempt"] = time.time()
        
        try:
            response = requests.get(url, timeout=config.REQUEST_TIMEOUT_S)
            response.raise_for_status()
            
            try:
                data = response.json()
            except ValueError as e:
                logging.warning(f"Module '{name}' returned invalid JSON: {e}")
                self.state[name]["status"] = "DEGRADED"
                self.state[name]["data"] = module_schemas.validate_and_fill({}, name)
                return
            
            if name == "vision":
                data = adapt_vision_response(data)

            validated = module_schemas.validate_and_fill(data, name)
            self._update_module_state(name, validated, "ONLINE")
            
        except ConnectionError as e:
            logging.error(f"ConnectionError polling module '{name}': {e}")
            self.state[name]["status"] = "OFFLINE"
            self.state[name]["data"] = module_schemas.validate_and_fill({}, name)
            self.state[name]["retry_count"] += 1
            
        except (Timeout, HTTPError, Exception) as e:
            logging.error(f"Timeout/HTTPError polling module '{name}': {e}")
            self.state[name]["status"] = "DEGRADED"
            self.state[name]["data"] = module_schemas.validate_and_fill({}, name)
            self.state[name]["retry_count"] += 1

def log_change(filename, change_title, what_changed, why, status="DONE"):
    try:
        import datetime, os
        entry = f"""
## [{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] — {change_title}
**File:** {filename}
**What changed:** {what_changed}
**Why:** {why}
**Status:** {status}
"""
        log_path = os.path.join(BASE_DIR, "FALCON_devlog.md")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(entry)
        print(f"[DEVLOG] {change_title} logged.")
    except Exception as e:
        print(f"Failed to log change: {e}")

if __name__ == "__main__":
    print("Testing IntegrationBridge in Live mode...")
    bridge = IntegrationBridge()
    bridge.start()
    
    time.sleep(1.0)
    print("\nInitial statuses:", bridge.get_module_status())
    
    full_state = bridge.get_full_state()
    health_data = full_state.get("health", {})
    decision_data = full_state.get("decision", {})
    flight_data = full_state.get("flight", {})
    print("Health score:", health_data.get("health_score"))
    print("Decision action:", decision_data.get("action"))
    print("Flight mode:", flight_data.get("mode"))
    
    # Test version change
    print("\nSimulating health version change...")
    bridge.state["health"]["data"]["module_version"] = "2.0.0"
    bridge._update_module_state("health", bridge.state["health"]["data"], "ONLINE")
    print("Status after version change:", bridge.get_module_status()["health"])
    print("Toast pending:", bridge.state["health"]["toast_pending"])
    
    bridge.stop()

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