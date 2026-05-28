# decision_engine.py
# FALCON Decision Engine — Sruthy
# Port: 8001 | Endpoint: GET /decision

import os
import sys
import threading
import time
import logging

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

import requests
from fastapi import FastAPI
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("DecisionEngine")

# --- Config ---
# Try to load project config.py, else fall back to hardcoded defaults
try:
    import config
    HOST = getattr(config, "HOST", "127.0.0.1")
    HEALTH_URL        = config.MODULE_APIS["health"]["url"]    # http://HOST:8000/health
    VISION_URL        = config.MODULE_APIS["vision"]["url"]    # http://HOST:8002/vision
    FLIGHT_LAND_URL   = f"http://{HOST}:8003/land"
    FLIGHT_TARGET_URL = f"http://{HOST}:8003/target"
    FLIGHT_DISARM_URL = f"http://{HOST}:8003/disarm"
except ImportError:
    HOST = "127.0.0.1"
    HEALTH_URL        = "http://127.0.0.1:8000/health"
    VISION_URL        = "http://127.0.0.1:8002/vision"
    FLIGHT_LAND_URL   = "http://127.0.0.1:8003/land"
    FLIGHT_TARGET_URL = "http://127.0.0.1:8003/target"
    FLIGHT_DISARM_URL = "http://127.0.0.1:8003/disarm"

POLL_RATE_HZ  = 10
REQUEST_TIMEOUT = 0.5
MODULE_VERSION  = "1.0.0"


# ==========================================
# Decision Engine Core Implementation
# ==========================================
class DecisionEngine:
    """
    Central Decision-Making Module for FALCON.
    Runs a 10Hz background thread to fuse diagnostic health alerts and AI safe landing zones,
    directing drone autopilot states while handling network offline fallbacks gracefully.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(DecisionEngine, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        # Shared Decision States (Protected by Lock)
        self.state_lock = threading.Lock()
        self.action = "STANDBY"
        self.landing_zone = None
        self.zone_type = "unknown"
        self.confidence = 1.0
        self.reason = "System nominal. Health 100.0%. No anomalies detected."
        self.status = "ONLINE"
        
        # Thread Controls
        self.running = False
        self.thread = None
        
        # Anti-Spam state tracking for Flight Controller POSTs
        self.last_action_sent = None
        self.last_action_time = 0.0
        
        # Logging flags for offline state transitions
        self.health_online = True
        self.vision_online = True
        
        self._initialized = True

    def start(self):
        """Starts background 10Hz sensor fusion and polling thread."""
        with self.state_lock:
            if self.running:
                return
            self.running = True
            
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        logger.info("FALCON Decision Engine thread started at 10Hz.")

    def stop(self):
        """Stops background polling thread."""
        with self.state_lock:
            self.running = False
        if self.thread:
            self.thread.join(timeout=1.5)
        logger.info("FALCON Decision Engine thread stopped.")

    def _run_loop(self):
        dt = 1.0 / POLL_RATE_HZ
        while True:
            with self.state_lock:
                if not self.running:
                    break
                    
            start_time = time.time()
            try:
                self._step()
            except Exception as e:
                logger.error(f"Error in Decision Engine loop step: {e}", exc_info=True)
                
            elapsed = time.time() - start_time
            sleep_time = max(0.005, dt - elapsed)
            time.sleep(sleep_time)

    def _step(self):
        """Single processing step: fetches inputs, executes logic, sends triggers."""
        # 1. Fetch Health Monitor data (port 8000)
        health_data = self._fetch_health_state()
        
        # 2. Fetch Vision Module data (port 8002)
        vision_data = self._fetch_vision_state()
        
        # 3. Process Autopilot decision logic under lock
        with self.state_lock:
            health_score = health_data.get("health_score", 100.0)
            alert_state = health_data.get("alert_state", "NORMAL")
            failure_type = health_data.get("failure_type", "Healthy")
            remaining_controllability = health_data.get("remaining_controllability", 100.0)
            
            # Find best safe zone in Vision zones list (highest confidence)
            safe_zones = vision_data.get("safe_zones", [])
            best_zone = None
            vision_confidence = 0.0
            
            if safe_zones:
                # Find maximum confidence zone
                best_zone = max(safe_zones, key=lambda z: z.get("confidence", 0.0))
                vision_confidence = best_zone.get("confidence", 0.0)
                
            # Autopilot Rules Mapping
            # A: Extreme Emergency - MOTOR CUT (DISARM)
            # If critical, score < 10, emergency active, and all safe landing zones are blocked (0 safe zones)
            if health_score < 10.0 and alert_state == "EMERGENCY_LANDING" and len(safe_zones) == 0:
                new_action = "DISARM"
                self.landing_zone = None
                self.zone_type = "unknown"
                self.reason = f"Unrecoverable: Health {health_score:.1f}%. Safe zones blocked. Cutting power."
                
            # B: Critical Emergency - LAND
            elif alert_state == "EMERGENCY_LANDING" or health_score < 30.0:
                new_action = "EMERGENCY_LAND"
                if best_zone:
                    self.landing_zone = {
                        "x": float(best_zone.get("x", 0.0)),
                        "y": float(best_zone.get("y", 0.0)),
                        "z": float(best_zone.get("z", 0.0))
                    }
                    self.zone_type = best_zone.get("zone_type", "clear_ground")
                else:
                    self.landing_zone = {"x": 0.0, "y": 0.0, "z": 0.0}
                    self.zone_type = "origin_fallback"
                self.reason = f"Critical: {failure_type}. Health {health_score:.1f}%. Auto-landing initiated."
                
            # C: Medium Emergency - HOVER
            elif alert_state == "WARNING" or health_score < 55.0:
                new_action = "HOVER"
                self.landing_zone = None
                self.zone_type = "unknown"
                self.reason = f"Warning: {failure_type}. Health {health_score:.1f}%. Holding position."
                
            # D: Loss of Control - RETURN TO origin fallback
            elif remaining_controllability < 40.0:
                new_action = "RETURN_HOME"
                self.landing_zone = {"x": 0.0, "y": 0.0, "z": 0.0}
                self.zone_type = "origin_fallback"
                self.reason = f"Controllability at {remaining_controllability:.1f}%. Returning to home."
                
            # E: Degraded System Status
            elif health_score < 70.0:
                new_action = "HOVER"
                self.landing_zone = None
                self.zone_type = "unknown"
                self.reason = f"Degraded health {health_score:.1f}%. Monitoring closely."
                
            # F: System Nominal
            else:
                new_action = "STANDBY"
                self.landing_zone = None
                self.zone_type = "unknown"
                self.reason = f"System nominal. Health {health_score:.1f}%. No anomalies detected."
                
            # Track action state transitions
            if new_action != self.action:
                logger.info(f"ACTION TRANSITION: {self.action} -> {new_action} (Reason: {self.reason})")
                self.action = new_action
                
            # Calculate final fusion decision confidence
            self.confidence = (health_score / 100.0 * 0.6) + (vision_confidence * 0.4)
            self.confidence = float(min(1.0, max(0.0, self.confidence)))
            
        # 4. Trigger Flight Control API Calls with Anti-Spam Control
        self._trigger_flight_commands()

    def _fetch_health_state(self):
        """Requests telemetry and alert profiles from Health Monitor API resiliently."""
        try:
            res = requests.get(HEALTH_URL, timeout=REQUEST_TIMEOUT)
            res.raise_for_status()
            
            if not self.health_online:
                logger.info("Arjun's Health Monitor API has reconnected.")
                self.health_online = True
                
            return res.json()
        except Exception as e:
            if self.health_online:
                logger.warning(f"Arjun's Health Monitor API went offline: {e}")
                self.health_online = False
                
            # Safe nominal defaults during server downtime
            return {
                "health_score": 100.0,
                "alert_state": "NORMAL",
                "anomalies": {},
                "failure_type": "Healthy",
                "remaining_controllability": 100.0
            }

    def _fetch_vision_state(self):
        """Requests Safe Landing Zones and Obstacles from Vision API resiliently."""
        try:
            res = requests.get(VISION_URL, timeout=REQUEST_TIMEOUT)
            res.raise_for_status()
            
            if not self.vision_online:
                logger.info("Abi's Vision API has reconnected.")
                self.vision_online = True
                
            return res.json()
        except Exception as e:
            if self.vision_online:
                logger.warning(f"Abi's Vision API went offline: {e}")
                self.vision_online = False
                
            # Safe defaults during server downtime
            return {
                "safe_zones": [],
                "obstacles": [],
                "status": "OFFLINE"
            }

    def _trigger_flight_commands(self):
        """Dispatches commands to Sijadh's Autopilot API enforcing transitions and cool-downs."""
        with self.state_lock:
            current_action = self.action
            target_pos = self.landing_zone
            
        # Anti-Spam triggers: check if action has shifted or if 30s cooldown expired
        now = time.time()
        cooldown_elapsed = (now - self.last_action_time) > 30.0
        
        if (current_action != self.last_action_sent) or cooldown_elapsed:
            # We only send commands for active emergency safety maneuvers (DISARM, LAND, RETURN_HOME)
            if current_action == "DISARM":
                logger.info(f"Triggering Flight Controller DISARM: -> {FLIGHT_DISARM_URL}")
                self._post_to_flight_api(FLIGHT_DISARM_URL, None)
                
            elif current_action == "EMERGENCY_LAND":
                logger.info(f"Triggering Flight Controller EMERGENCY LANDING to {target_pos}...")
                # First set target waypoint
                self._post_to_flight_api(FLIGHT_TARGET_URL, target_pos)
                # Next trigger safe descent landing
                self._post_to_flight_api(FLIGHT_LAND_URL, None)
                
            elif current_action == "RETURN_HOME":
                logger.info(f"Triggering Flight Controller RETURN HOME to origin {target_pos}...")
                self._post_to_flight_api(FLIGHT_TARGET_URL, target_pos)
                
            # Record trigger timestamps and sent action states
            self.last_action_sent = current_action
            self.last_action_time = now

    def _post_to_flight_api(self, url, json_data):
        """Sends REST command to Flight Autopilot API with no-crash offline wrapping."""
        try:
            res = requests.post(url, json=json_data, timeout=REQUEST_TIMEOUT)
            res.raise_for_status()
            logger.info(f"Autopilot REST trigger successful: {url}")
            return True
        except Exception as e:
            # Skip triggers if flight controller is currently loading/offline and log warning
            logger.warning(f"Sijadh's Flight Autopilot API offline or failed to post to {url}: {e}")
            return False

    def get_state(self):
        """Snapshots thread-safe values to serve GET request client."""
        with self.state_lock:
            return {
                "action": self.action,
                "landing_zone": dict(self.landing_zone) if self.landing_zone else None,
                "zone_type": self.zone_type,
                "confidence": float(self.confidence),
                "reason": self.reason,
                "module_version": MODULE_VERSION,
                "status": self.status
            }


# ==========================================
# FastAPI HTTP Server Setup
# ==========================================
app = FastAPI(title="FALCON Decision Engine Safety Brain API")
engine = DecisionEngine()


@app.get("/decision")
def get_decision_state():
    """Polled at 10Hz by Integration Bridge to synchronize system dashboard."""
    return engine.get_state()


# ==========================================
# Developer Devlog and Launcher
# ==========================================
def log_change(filename, change_title, what_changed, why, status="DONE"):
    try:
        import datetime
        entry = f"""
## [{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] — {change_title}
**File:** {filename}
**What changed:** {what_changed}
**Why:** {why}
**Status:** {status}
"""
        log_path = os.path.join(PROJECT_ROOT, "FALCON_devlog.md")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(entry)
        print(f"[DEVLOG] {change_title} logged.")
    except Exception as e:
        print(f"Failed to log change: {e}")


if __name__ == "__main__":
    engine.start()
    
    # Port configuration from config or default 8001
    port = 8001
    logger.info(f"FALCON Decision Engine booted on port {port}. Press CTRL+C to terminate.")
    
    log_change(
        filename="decision_engine.py",
        change_title="Decision Engine started",
        what_changed="Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic",
        why="Provide real-time safety decision making for FALCON integration bridge",
        status="DONE"
    )
    
    try:
        uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
    finally:
        engine.stop()
        # Auto-update FALCON project report
        try:
            from report_updater import update_report_timestamp
            update_report_timestamp()
        except ImportError:
            pass
