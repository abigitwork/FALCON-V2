import os
import time
import math
import random
import logging

try:
    import airsim
    AIRSIM_AVAILABLE = True
except ImportError:
    AIRSIM_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

class DroneTelemetryClient:
    """
    Unified client to retrieve drone telemetry.
    Attempts to connect to a running AirSim simulation environment.
    Only supports live connection with retry logic. No synthetic mock generation.
    """
    def __init__(self, airsim_ip=None):
        if airsim_ip is None or airsim_ip == "127.0.0.1":
            try:
                import config
                airsim_ip = getattr(config, "HOST", "127.0.0.1")
            except ImportError:
                airsim_ip = "127.0.0.1"
        self.airsim_ip = airsim_ip
        self.client = None
        self.active_faults = {
            "battery_collapse": False,
            "motor_degradation": False,
            "gps_spoofing": False,
            "gps_loss": False,
            "unstable_vibration": False
        }
        
        # State variables for Battery Simulation model
        self.last_poll_time = time.time()
        self.battery_voltage = 16.8   # 4S Battery fully charged
        
        if not AIRSIM_AVAILABLE:
            raise ImportError("AirSim library not found. Please install the airsim package.")

        MAX_RETRIES = 3
        RETRY_DELAY = 5
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                self.client = airsim.MultirotorClient(ip=self.airsim_ip)
                self.client.confirmConnection()
                print(f"[OK] AirSim connected on attempt {attempt}")
                break
            except Exception as e:
                print(f"[WAIT] AirSim not ready (attempt {attempt}/{MAX_RETRIES}): {e}")
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_DELAY)
                else:
                    raise ConnectionError(
                        "AirSim not running after "
                        f"{MAX_RETRIES} attempts. "
                        "Start AirSim environment first."
                    )

    def inject_fault(self, fault_name, state=True):
        """Injects a specific fault into the telemetry feed."""
        if fault_name in self.active_faults:
            self.active_faults[fault_name] = state
            logging.info(f"Fault '{fault_name}' set to {state}")
        else:
            logging.error(f"Unknown fault: {fault_name}")

    def clear_all_faults(self):
        """Clears all active faults."""
        for fault in self.active_faults:
            self.active_faults[fault] = False
        logging.info("All injected faults cleared.")

    def get_telemetry(self):
        """
        Polls and returns fused telemetry dictionary from AirSim.
        """
        try:
            # Check connection
            state = self.client.getMultirotorState()
            imu_data = self.client.getImuData()
            gps_data = self.client.getGpsData()
            baro_data = self.client.getBarometerData()
            
            t = time.time()
            
            # Extract standard fields
            pos = state.kinematics_estimated.position
            vel = state.kinematics_estimated.linear_velocity
            acc = imu_data.linear_acceleration
            gyro = imu_data.angular_velocity
            
            # Extract motor speeds (AirSim returns rotor states if available)
            rpms = [0.0, 0.0, 0.0, 0.0]
            if hasattr(state, "rotor_states") and state.rotor_states is not None:
                rotors = state.rotor_states.rotors
                for i in range(min(len(rotors), 4)):
                    # AirSim rotor speed is in rad/s, convert to RPM: rad/s * 60 / (2 * pi)
                    rpms[i] = rotors[i].speed * 60 / (2 * math.pi)
            else:
                # Use default/estimated rotor RPMs based on Z velocity or mock
                # Hover RPM around 5300. If rising, higher, if falling, lower.
                base_rpm = 5300.0 - (vel.z_val * 150.0) # upward in NED is negative Z
                rpms = [base_rpm] * 4

            # AirSim doesn't have a direct battery voltage API in standard multirotor state,
            # so we model battery discharge based on time and motor speeds if not provided.
            # We will maintain battery state inside the client.
            dt = t - self.last_poll_time
            self.last_poll_time = t
            if dt > 0.5:
                dt = 0.1 # Cap timestep if there was a pause
                
            # Base discharge + proportional to motor RPMs
            avg_rpm = sum(rpms) / 4.0
            discharge_rate = 0.005 + (avg_rpm / 8000.0) * 0.015
            self.battery_voltage -= discharge_rate * dt
            
            # Handle Fault Injections on top of AirSim telemetry
            # 1. Battery collapse
            if self.active_faults["battery_collapse"]:
                # Rapid voltage drop to critical
                self.battery_voltage = max(11.2, self.battery_voltage - 1.8 * dt)
                
            voltage = self.battery_voltage
            battery_pct = max(0.0, (voltage - 13.0) / (16.8 - 13.0) * 100.0)
                
            # 2. Motor Degradation
            if self.active_faults["motor_degradation"]:
                rpms[0] = rpms[0] * 0.5 # Motor 0 drops to 50% RPM
                
            # Support multiple versions of AirSim GpsData
            if hasattr(gps_data, "gps_location"):
                lat = gps_data.gps_location.latitude
                lon = gps_data.gps_location.longitude
                alt = gps_data.gps_location.altitude
            elif hasattr(gps_data, "gnss") and hasattr(gps_data.gnss, "geo_point"):
                lat = gps_data.gnss.geo_point.latitude
                lon = gps_data.gnss.geo_point.longitude
                alt = gps_data.gnss.geo_point.altitude
            else:
                lat = 0.0
                lon = 0.0
                alt = 0.0
            
            if self.active_faults["gps_loss"]:
                lat, lon, alt = 0.0, 0.0, 0.0
            elif self.active_faults["gps_spoofing"]:
                # Drifts rapidly away
                lat += random.uniform(-0.01, 0.01)
                lon += random.uniform(-0.01, 0.01)
                
            # 4. Unstable vibration (Spikes on IMU Accelerometer)
            acc_x = acc.x_val
            acc_y = acc.y_val
            acc_z = acc.z_val
            if self.active_faults["unstable_vibration"]:
                acc_x += random.gauss(0, 4.0)
                acc_y += random.gauss(0, 4.0)
                acc_z += random.gauss(0, 4.0)

            return {
                "timestamp": t,
                "gps_lat": lat,
                "gps_lon": lon,
                "gps_alt": alt,
                "imu_acc_x": acc_x,
                "imu_acc_y": acc_y,
                "imu_acc_z": acc_z,
                "imu_gyro_roll": gyro.x_val,
                "imu_gyro_pitch": gyro.y_val,
                "imu_gyro_yaw": gyro.z_val,
                "baro_alt": baro_data.altitude,
                "baro_press": baro_data.pressure,
                "battery_voltage": voltage,
                "battery_pct": battery_pct,
                "motor_rpm_0": rpms[0],
                "motor_rpm_1": rpms[1],
                "motor_rpm_2": rpms[2],
                "motor_rpm_3": rpms[3],
                "vx": vel.x_val,
                "vy": vel.y_val,
                "vz": vel.z_val,
            }
        except Exception as e:
            logging.error(f"AirSim connection error during polling: {e}")
            raise

def log_change(filename, change_title, what_changed, why, status="DONE"):
    import datetime, os
    entry = f"""
## [{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] — {change_title}
**File:** {filename}
**What changed:** {what_changed}
**Why:** {why}
**Status:** {status}
"""
    log_path = os.path.join(os.path.dirname(__file__), "..", "FALCON_devlog.md")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(entry)
    print(f"[DEVLOG] {change_title} logged.")

if __name__ == "__main__":
    print("Initializing Drone Telemetry Client...")
    try:
        client = DroneTelemetryClient()
        print("Polling telemetry for 1 second:")
        for _ in range(5):
            data = client.get_telemetry()
            print(f"Alt: {data['baro_alt']:.2f}m, Batt: {data['battery_voltage']:.2f}V, Mot0: {data['motor_rpm_0']:.0f} RPM")
            time.sleep(0.2)
    except Exception as e:
        print(f"[ERROR] Telemetry client failed: {e}")
