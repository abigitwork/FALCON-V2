import os
import sys
import threading
import time
import math
import random
import logging

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

import ctypes
from ctypes import wintypes
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("FlightController")

# Try to import AirSim
try:
    import airsim
    AIRSIM_AVAILABLE = True
except ImportError:
    AIRSIM_AVAILABLE = False

# Camera poses — FPV (default) and Bird's Eye
if AIRSIM_AVAILABLE:
    CAMERA_FPV = {
        "position": airsim.Vector3r(0.0, 0.0, 0.0),
        "orientation": airsim.to_quaternion(0.0, 0.0, 0.0)  # forward, level
    }
    CAMERA_BIRD = {
        "position": airsim.Vector3r(0.0, 0.0, -12.0),       # 12m above drone
        "orientation": airsim.to_quaternion(-1.5708, 0.0, 0.0)  # pitch -90°, straight down
    }
else:
    CAMERA_FPV = None
    CAMERA_BIRD = None

DRONE_MESH_NAME = "Drone1"

# Try to load project config
try:
    import config
    HOST = getattr(config, "HOST", "127.0.0.1")
except ImportError:
    HOST = "127.0.0.1"


# ==========================================
# Windows Gamepad API Mapping (winmm.dll)
# ==========================================
class JOYINFOEX(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("dwXpos", wintypes.DWORD),
        ("dwYpos", wintypes.DWORD),
        ("dwZpos", wintypes.DWORD),
        ("dwRpos", wintypes.DWORD),
        ("dwUpos", wintypes.DWORD),
        ("dwVpos", wintypes.DWORD),
        ("dwButtons", wintypes.DWORD),
        ("dwButtonNumber", wintypes.DWORD),
        ("dwPOV", wintypes.DWORD),
        ("dwReserved1", wintypes.DWORD),
        ("dwReserved2", wintypes.DWORD)
    ]

# Joystick return flags
JOY_RETURNX = 0x00000001
JOY_RETURNY = 0x00000002
JOY_RETURNZ = 0x00000004
JOY_RETURNR = 0x00000008
JOY_RETURNU = 0x00000010
JOY_RETURNV = 0x00000020
JOY_RETURNPOV = 0x00000040
JOY_RETURNBUTTONS = 0x00000080
JOY_RETURNALL = (JOY_RETURNX | JOY_RETURNY | JOY_RETURNZ | JOY_RETURNR | JOY_RETURNU | JOY_RETURNV | JOY_RETURNPOV | JOY_RETURNBUTTONS)

# Load WinMM.dll for joystick polling
try:
    winmm = ctypes.windll.winmm
except (AttributeError, OSError):
    winmm = None


def get_xbox_gamepad_state():
    """
    Directly query Windows Multimedia APIs for connected gamepad inputs using ctypes.
    Ensures zero dependency installation. Returns normalized values or None if disconnected.
    """
    if winmm is None:
        return None
        
    joy_info = JOYINFOEX()
    joy_info.dwSize = ctypes.sizeof(JOYINFOEX)
    joy_info.dwFlags = JOY_RETURNALL
    
    # Poll Joystick ID 0 (first device)
    res = winmm.joyGetPosEx(0, ctypes.byref(joy_info))
    if res == 0:
        # Joystick neutral center is 32768 for 16-bit axes (0 - 65535)
        # Left Stick (X, Y)
        ls_x = (joy_info.dwXpos - 32768.0) / 32768.0
        ls_y = -(joy_info.dwYpos - 32768.0) / 32768.0  # Invert Y so forward is positive
        
        # Right Stick (Z, R)
        rs_x = (joy_info.dwZpos - 32768.0) / 32768.0
        rs_y = -(joy_info.dwRpos - 32768.0) / 32768.0
        
        # Buttons bitmask
        buttons_pressed = joy_info.dwButtons
        
        # Check active movement (add a deadzone of ~10% to prevent noise triggers)
        deadzone = 0.12
        is_active = (
            abs(ls_x) > deadzone or 
            abs(ls_y) > deadzone or 
            abs(rs_x) > deadzone or 
            abs(rs_y) > deadzone or 
            buttons_pressed != 0
        )
        
        return {
            "ls_x": ls_x,
            "ls_y": ls_y,
            "rs_x": rs_x,
            "rs_y": rs_y,
            "buttons": buttons_pressed,
            "is_active": is_active
        }
        
    return None

def safe_disarm(client):
    try:
        import airsim
        state = client.getMultirotorState()
        # Only disarm if landed
        if state.landed_state != airsim.LandedState.Landed:
            logger.warning("Disarm skipped — vehicle not in Landed state")
            return False
        # Ensure API control is active before disarming
        if not client.isApiControlEnabled():
            client.enableApiControl(True)
            time.sleep(0.2)
        client.armDisarm(False)
        client.releaseApiControl()
        return True
    except Exception as e:
        logger.error(f"safe_disarm failed: {e}")
        return False

def safe_arm_and_takeoff(client, altitude=5.0):
    try:
        client.enableApiControl(True)   # 1. API control first
        time.sleep(0.2)
        client.armDisarm(True)          # 2. Arm after
        time.sleep(0.3)
        client.takeoffAsync(altitude).join()  # 3. Takeoff
        return True
    except Exception as e:
        logger.error(f"safe_arm_and_takeoff failed: {e}")
        return False


# ==========================================
# Flight Controller Core Implementation
# ==========================================
class FlightController:
    """
    Resilient autopilot controller for FALCON.
    Polled at 10Hz to handle stabilizer dynamics, Xbox overrides, and waypoint guidance.
    Connects to AirSim strictly. No mock simulation fallback.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(FlightController, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, airsim_ip=None):
        if self._initialized:
            return
            
        self.airsim_ip = airsim_ip or HOST
        self.client = None
        
        # Core Flight States
        self.mode = "MANUAL"  # MANUAL, TAKEOFF, GUIDED, LAND, LANDED
        self.position = {"x": 0.0, "y": 0.0, "z": 0.0}
        self.target = None
        self.progress = 0.0
        self.velocity = {"vx": 0.0, "vy": 0.0, "vz": 0.0}
        self.xbox_active = False
        self.module_version = "1.0.0"
        self.status = "ONLINE"
        
        # Internal Threading & Guidance States
        self.state_lock = threading.Lock()
        self.running = False
        self.thread = None
        self.last_xbox_time = 0.0
        self.guide_start_pos = {"x": 0.0, "y": 0.0, "z": 0.0}
        self.guide_start_dist = 0.0
        self.bird_view_active = False
        self.land_triggered = False
        self._y_btn_prev = False
        
        # Connect AirSim
        if not AIRSIM_AVAILABLE:
            raise ImportError("AirSim library not found. Please install the airsim package.")
            
        self._connect_airsim()
        self._initialized = True

    def _connect_airsim(self):
        MAX_RETRIES = 3
        RETRY_DELAY = 5
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self.client = airsim.MultirotorClient(ip=self.airsim_ip, timeout_value=1.5)
                self.client.confirmConnection()
                logger.info(f"[OK] AirSim connected on attempt {attempt}")
                break
            except Exception as e:
                logger.warning(f"[WAIT] AirSim not ready (attempt {attempt}/{MAX_RETRIES}): {e}")
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_DELAY)
                else:
                    raise ConnectionError(
                        "AirSim not running after "
                        f"{MAX_RETRIES} attempts. "
                        "Start AirSim environment first."
                    )

    def toggle_camera(self):
        try:
            pose = CAMERA_BIRD if not self.bird_view_active else CAMERA_FPV
            self.client.simSetCameraPose(
                "0",
                airsim.Pose(pose["position"], pose["orientation"])
            )
            # Also switch the named capture camera for Abi's vision feed
            self.client.simSetCameraPose(
                "front_center",
                airsim.Pose(pose["position"], pose["orientation"])
            )

            # Hide drone mesh in bird view, restore in FPV
            try:
                if not self.bird_view_active:
                    self.client.simSetObjectScale(DRONE_MESH_NAME, airsim.Vector3r(0.0001, 0.0001, 0.0001))
                else:
                    self.client.simSetObjectScale(DRONE_MESH_NAME, airsim.Vector3r(1.0, 1.0, 1.0))
            except Exception as e:
                logger.warning(f"Could not set drone scale for {DRONE_MESH_NAME}: {e}")
                try:
                    objects = self.client.simListSceneObjects()
                    drone_candidates = [o for o in objects if any(k in o.lower() for k in ["pawn", "drone", "multirotor", "bp"])]
                    logger.info(f"Drone mesh candidates: {drone_candidates}")
                except Exception:
                    pass

            self.bird_view_active = not self.bird_view_active
            logger.info(f"Camera switched to {'BIRD' if self.bird_view_active else 'FPV'}")
        except Exception as e:
            logger.error(f"Camera toggle failed: {e}")

    def reset_camera_fpv(self):
        """Force reset to FPV — call on disarm or landing."""
        try:
            self.client.simSetCameraPose(
                "0",
                airsim.Pose(CAMERA_FPV["position"], CAMERA_FPV["orientation"])
            )
            self.client.simSetCameraPose(
                "front_center",
                airsim.Pose(CAMERA_FPV["position"], CAMERA_FPV["orientation"])
            )

            try:
                self.client.simSetObjectScale(DRONE_MESH_NAME, airsim.Vector3r(1.0, 1.0, 1.0))
            except Exception as e:
                logger.warning(f"Could not reset drone scale for {DRONE_MESH_NAME}: {e}")
                try:
                    objects = self.client.simListSceneObjects()
                    drone_candidates = [o for o in objects if any(k in o.lower() for k in ["pawn", "drone", "multirotor", "bp"])]
                    logger.info(f"Drone mesh candidates: {drone_candidates}")
                except Exception:
                    pass

            self.bird_view_active = False
            logger.info("Camera reset to FPV")
        except Exception as e:
            logger.error(f"Camera FPV reset failed: {e}")


    def start(self):
        """Starts the background 10Hz autopilot and telemetry polling thread."""
        with self.state_lock:
            if self.running:
                return
            self.running = True
            
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        logger.info("Flight controller background loop initiated at 10Hz.")

    def stop(self):
        """Stops background loop."""
        with self.state_lock:
            self.running = False
        if self.thread:
            self.thread.join(timeout=1.5)
        logger.info("Flight controller background loop terminated.")

    def _run_loop(self):
        dt = 0.1  # 10Hz
        while True:
            with self.state_lock:
                if not self.running:
                    break
                    
            start_time = time.time()
            try:
                self._step(dt)
            except Exception as e:
                logger.error(f"Error in flight control loop step: {e}", exc_info=True)
                
            elapsed = time.time() - start_time
            sleep_time = max(0.005, dt - elapsed)
            time.sleep(sleep_time)

    def _step(self, dt):
        """Executes a single periodic step at 10Hz."""
        # 1. Gamepad Input Override Check
        xbox_state = get_xbox_gamepad_state()
        now = time.time()
        
        with self.state_lock:
            # Process Xbox Y Button (0x8000) for Camera Toggle
            if xbox_state:
                buttons = xbox_state.get("buttons", 0)
                y_pressed = bool(buttons & 0x8000)
                if y_pressed and not self._y_btn_prev:
                    self.toggle_camera()
                self._y_btn_prev = y_pressed
            else:
                self._y_btn_prev = False

            if xbox_state and xbox_state["is_active"]:
                if not self.xbox_active:
                    logger.info("Xbox Gamepad Override Detected. Entering MANUAL Mode.")
                    self.xbox_active = True
                    self.mode = "MANUAL"
                    # Release AirSim API control to allow manual sticks to fly
                    if self.client:
                        try:
                            self.client.releaseApiControl()
                        except Exception as e:
                            logger.error(f"Failed to release API control: {e}")
                self.last_xbox_time = now
            elif self.xbox_active and (now - self.last_xbox_time > 1.5):
                logger.info("Xbox controller inactive for >1.5s. Releasing manual override.")
                self.xbox_active = False
                if self.client:
                    try:
                        self.client.releaseApiControl()
                        time.sleep(0.5)          # let AirSim state settle
                        self.client.enableApiControl(True)
                    except Exception as e:
                        logger.error(f"Failed to re-enable API control: {e}")
                
            # 2. Guidance & Stabilizer execution
            self._step_live_airsim(dt, xbox_state)

    def _step_live_airsim(self, dt, xbox_state):
        """Polls hardware sensors and executes active guidance via AirSim."""
        try:
            # Fetch raw multirotor state
            state = self.client.getMultirotorState()
            pos = state.kinematics_estimated.position
            vel = state.kinematics_estimated.linear_velocity
            
            # Map NED coordinates (positive Z = height)
            self.position = {"x": pos.x_val, "y": pos.y_val, "z": -pos.z_val}
            self.velocity = {"vx": vel.x_val, "vy": vel.y_val, "vz": -vel.z_val}
            
            if self.xbox_active:
                # MANUAL pilot mode - manual controller coordinates are direct
                self.progress = 0.0
                return
                
            # Guided/Auto navigation controls
            if self.mode == "TAKEOFF":
                # Check hover altitude (e.g. 10m target)
                if self.position["z"] >= 9.5:
                    logger.info("Takeoff complete. Stabilizing at hover altitude.")
                    self.mode = "GUIDED"
                    self.target = {"x": self.position["x"], "y": self.position["y"], "z": 10.0}
                    self.guide_start_pos = dict(self.position)
                    self.guide_start_dist = 0.0
                    self.progress = 100.0
                else:
                    self.progress = min(100.0, (self.position["z"] / 10.0) * 100.0)
                    
            elif self.mode == "GUIDED":
                if self.target:
                    tx, ty, tz = self.target["x"], self.target["y"], self.target["z"]
                    
                    dx = tx - self.position["x"]
                    dy = ty - self.position["y"]
                    dz = tz - self.position["z"]
                    cur_dist = math.sqrt(dx**2 + dy**2 + dz**2)
                    
                    if self.guide_start_dist < 0.5:
                        self.guide_start_dist = cur_dist
                        
                    if cur_dist < 0.5:
                        # Target reached - stabilize/hover
                        self.client.hoverAsync()
                        self.target = None # Stop updating target to avoid 10Hz hover spams
                        self.progress = 100.0
                        logger.info("Target waypoint reached. Autopilot holding position.")
                    else:
                        progress = (1.0 - (cur_dist / max(0.5, self.guide_start_dist))) * 100.0
                        self.progress = min(99.0, max(0.0, progress))
                else:
                    self.progress = 100.0
                    
            elif self.mode == "LAND":
                if self.land_start_alt < 0.1:
                    self.land_start_alt = self.position["z"]
                    
                # If landing finishes (Z ≈ 0, velocity ≈ 0)
                if self.position["z"] < 0.3 and abs(self.velocity["vz"]) < 0.1:
                    logger.info("Drone safely landed.")
                    self.mode = "LANDED"
                    safe_disarm(self.client)
                    self.reset_camera_fpv()
                    self.progress = 100.0
                else:
                    progress = (1.0 - (self.position["z"] / max(0.3, self.land_start_alt))) * 100.0
                    self.progress = min(99.0, max(0.0, progress))
                    
                    if self.client:
                        try:
                            if self.position["z"] > 5.0:
                                # High speed emergency descent at 2.5 m/s downwards
                                self.client.moveByVelocityAsync(0.0, 0.0, 2.5, 0.2)
                                self.land_triggered = False
                            else:
                                # Close to ground - soft touchdown landAsync() called once
                                if not self.land_triggered:
                                    self.client.landAsync()
                                    self.land_triggered = True
                        except Exception as e:
                            logger.error(f"Landing adjustment failed: {e}")
                    
            elif self.mode == "LANDED":
                self.progress = 100.0
                
        except Exception as e:
            logger.error(f"AirSim hardware polling crashed: {e}")
            raise

    def trigger_takeoff(self):
        """Initiates automatic takeoff sequence."""
        with self.state_lock:
            if self.mode in ["MANUAL", "LANDED"]:
                self.mode = "TAKEOFF"
                self.land_start_alt = 0.0
                
                if self.client:
                    success = safe_arm_and_takeoff(self.client, altitude=10.0)
                    if not success:
                        raise HTTPException(status_code=500, detail="AirSim hardware arm/takeoff failed")
                        
                logger.info("Flight mode transitioned: -> TAKEOFF")
                return {"status": "success", "message": "Takeoff sequence initiated"}
            else:
                raise HTTPException(status_code=400, detail=f"Cannot takeoff from current flight mode: {self.mode}")

    def trigger_land(self):
        """Initiates landing maneuver."""
        with self.state_lock:
            if self.mode in ["TAKEOFF", "GUIDED", "MANUAL"]:
                self.mode = "LAND"
                self.land_start_alt = self.position["z"]
                self.land_triggered = False
                
                if self.client:
                    try:
                        self.client.enableApiControl(True)
                        if self.position["z"] <= 5.0:
                            self.client.landAsync()
                            self.land_triggered = True
                        else:
                            # Height is above 5m, will execute high-speed descent in step loop
                            self.client.moveByVelocityAsync(0.0, 0.0, 2.5, 0.2)
                    except Exception as e:
                        logger.error(f"AirSim landing initiation failed: {e}")
                        raise HTTPException(status_code=500, detail=f"AirSim hardware failure: {e}")
                        
                logger.info(f"Flight mode transitioned: -> LAND starting from altitude {self.land_start_alt:.2f}m")
                return {"status": "success", "message": "Landing maneuver initiated"}
            else:
                raise HTTPException(status_code=400, detail=f"Cannot land from current flight mode: {self.mode}")

    def trigger_disarm(self):
        """Initiates urgent motor disarm sequence."""
        with self.state_lock:
            self.mode = "LANDED"
            self.target = None
            self.velocity = {"vx": 0.0, "vy": 0.0, "vz": 0.0}
            self.progress = 100.0
            
            if self.client:
                safe_disarm(self.client)
                    
            logger.info("Flight mode transitioned: -> LANDED (Emergency Disarmed)")
            return {"status": "success", "message": "Motors disarmed. Flight controller in LANDED state."}

    def set_target_waypoint(self, x, y, z):
        """Updates waypoint guidance target."""
        with self.state_lock:
            if self.mode in ["LANDED", "LAND"]:
                raise HTTPException(status_code=400, detail=f"Cannot set target waypoint during landing or landed: Mode is {self.mode}")
                
            self.mode = "GUIDED"
            self.target = {"x": x, "y": y, "z": z}
            self.guide_start_pos = dict(self.position)
            self.guide_start_dist = 0.0
            self.progress = 0.0
            
            if self.client:
                try:
                    self.client.enableApiControl(True)
                    self.client.moveToPositionAsync(x, y, -z, velocity=5.0)
                except Exception as e:
                    logger.error(f"AirSim waypoint movement initiation failed: {e}")
                    raise HTTPException(status_code=500, detail=f"AirSim hardware failure: {e}")
                    
            logger.info(f"New Waypoint Registered: Target {self.target} (GUIDED mode enabled)")
            return {"status": "success", "message": "Waypoint updated", "target": self.target}

    def get_state(self):
        """Returns the thread-safe flight status matching validation schemas."""
        with self.state_lock:
            return {
                "mode": self.mode,
                "position": dict(self.position),
                "target": dict(self.target) if self.target else None,
                "progress": float(self.progress),
                "velocity": dict(self.velocity),
                "xbox_active": bool(self.xbox_active),
                "bird_view": bool(self.bird_view_active),
                "module_version": self.module_version,
                "status": self.status
            }


# ==========================================
# FastAPI HTTP Server Setup
# ==========================================
app = FastAPI(title="FALCON Flight Controller Autopilot API")
controller = FlightController()


class WaypointInput(BaseModel):
    x: float
    y: float
    z: float


@app.get("/flight")
def get_flight_status():
    """Polled at 10Hz by Integration Bridge to synchronize system dashboard."""
    return controller.get_state()


@app.post("/takeoff")
def post_takeoff():
    """Command drone takeoff."""
    return controller.trigger_takeoff()


@app.post("/land")
def post_land():
    """Trigger landing maneuver (Decision Engine triggered)."""
    return controller.trigger_land()


@app.post("/disarm")
def post_disarm():
    """Trigger immediate motor cutoff / disarm (Decision Engine triggered)."""
    controller.reset_camera_fpv()
    if controller.client:
        try:
            import airsim
            state = controller.client.getMultirotorState()
            if state.landed_state == airsim.LandedState.Landed:
                result = safe_disarm(controller.client)
                controller.mode = "LANDED"
                controller.progress = 100.0
                return {"status": "disarmed" if result else "disarm_failed"}
            else:
                return {"status": "skipped", "reason": "vehicle not landed"}
        except Exception as e:
            logger.error(f"disarm endpoint failed: {e}")
            return {"status": "disarm_failed", "reason": str(e)}
    else:
        raise HTTPException(status_code=500, detail="AirSim client not connected")


@app.post("/camera/toggle")
def camera_toggle():
    controller.toggle_camera()
    return {
        "bird_view": controller.bird_view_active,
        "status": "BIRD" if controller.bird_view_active else "FPV"
    }

@app.post("/camera/reset")
def camera_reset():
    controller.reset_camera_fpv()
    return {"bird_view": False, "status": "FPV"}


@app.post("/target")
def post_target(payload: WaypointInput):
    """Set target coordinate guidance."""
    return controller.set_target_waypoint(payload.x, payload.y, payload.z)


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
    controller.start()
    
    # Port configuration from config or default
    port = 8003
    logger.info(f"FALCON Autopilot Service booted on port {port}. Press CTRL+C to terminate.")
    
    log_change(
        filename="flight_controller.py",
        change_title="Autopilot controller active",
        what_changed="Exposed FastAPI endpoints (/flight, /land, /disarm, /target) with Windows ctypes gamepad overrides",
        why="Provide resilient 10Hz autopilot guidance, stabilization, and handover control for CAPSTONE Integration Bridge",
        status="DONE"
    )
    
    try:
        uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
    finally:
        controller.stop()
        # Auto-update FALCON project report
        try:
            from report_updater import update_report_timestamp
            update_report_timestamp()
        except ImportError:
            pass
