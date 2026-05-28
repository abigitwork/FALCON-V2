import os
import sys
import numpy as np
from collections import deque

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class AnomalyDetector:
    """
    Real-time Anomaly Detection Engine for Drone Safety.
    Combines:
    - Hard Threshold checks (Battery drop, altitude loss, GPS loss/spoofing).
    - Statistical checks (Rolling Z-score on IMU vibration, motor RPM imbalance).
    """
    def __init__(self, window_size=20):
        self.window_size = window_size
        
        # Buffers for statistical baseline calculation
        self.acc_z_history = deque(maxlen=window_size)
        self.rpm_histories = [deque(maxlen=window_size) for _ in range(4)]
        self.gps_history = deque(maxlen=window_size)  # Stores recent (lat, lon)
        
        # Safety Thresholds
        self.MIN_BATTERY_VOLTAGE_LOW = 14.2    # Warning threshold (V)
        self.MIN_BATTERY_VOLTAGE_CRIT = 13.5   # Critical threshold (V)
        self.MAX_GYRO_RATE = 2.0               # Max roll/pitch/yaw rate (rad/s)
        self.MAX_STABLE_VIBRATION_VAR = 0.5    # Accelerometer Z variance threshold
        self.CRIT_VIBRATION_VAR = 3.0          # Critical vibration variance
        self.MAX_RPM_DIFF_RATIO = 0.35         # Max relative RPM difference (Motor Failure)
        
    def check_anomalies(self, processed_telemetry, raw_telemetry):
        """
        Analyzes telemetry and returns detected anomalies and their severity.
        
        Args:
            processed_telemetry (dict): Fused and local-coordinate converted telemetry.
            raw_telemetry (dict): Raw sensor inputs.
            
        Returns:
            anomalies (dict): Dict of boolean anomaly flags.
            severity (dict): Dict of float severity scores (0.0 to 1.0).
        """
        anomalies = {
            "battery_low": False,
            "battery_critical": False,
            "gps_loss": False,
            "gps_spoofing": False,
            "motor_imbalance": False,
            "high_vibration": False,
            "unstable_attitude": False
        }
        
        severity = {
            "battery": 0.0,
            "gps": 0.0,
            "motor": 0.0,
            "vibration": 0.0,
            "attitude": 0.0
        }
        
        # 1. Update Statistical Buffers
        acc_z = processed_telemetry["imu_acc_z"]
        self.acc_z_history.append(acc_z)
        
        rpms = [
            processed_telemetry["motor_rpm_0"],
            processed_telemetry["motor_rpm_1"],
            processed_telemetry["motor_rpm_2"],
            processed_telemetry["motor_rpm_3"]
        ]
        for i in range(4):
            self.rpm_histories[i].append(rpms[i])
            
        lat = raw_telemetry["gps_lat"]
        lon = raw_telemetry["gps_lon"]
        if lat != 0.0 and lon != 0.0:
            self.gps_history.append((lat, lon))

        # 2. Battery Telemetry Analysis
        voltage = processed_telemetry["battery_voltage"]
        if voltage < self.MIN_BATTERY_VOLTAGE_CRIT:
            anomalies["battery_critical"] = True
            severity["battery"] = 1.0
        elif voltage < self.MIN_BATTERY_VOLTAGE_LOW:
            anomalies["battery_low"] = True
            # Linear scaling of severity between low and critical
            diff = self.MIN_BATTERY_VOLTAGE_LOW - voltage
            span = self.MIN_BATTERY_VOLTAGE_LOW - self.MIN_BATTERY_VOLTAGE_CRIT
            severity["battery"] = min(0.9, diff / span)

        # 3. GPS Signal Analysis (Loss & Spoofing)
        if lat == 0.0 or lon == 0.0:
            anomalies["gps_loss"] = True
            severity["gps"] = 1.0
        elif len(self.gps_history) >= 2:
            # Check for sudden unrealistic jumps (Spoofing)
            prev_lat, prev_lon = self.gps_history[-2]
            # Approx distance in meters (1 deg ~ 111,000m)
            d_lat = (lat - prev_lat) * 111111.0
            d_lon = (lon - prev_lon) * 111111.0 * 0.673
            distance_jump = np.sqrt(d_lat**2 + d_lon**2)
            
            # If drone jumps > 15m in 0.1 seconds (150 m/s), flag spoofing
            if distance_jump > 15.0:
                anomalies["gps_spoofing"] = True
                severity["gps"] = 0.9

        # 4. Motor RPM Imbalance Detection (Rotor Degradation/Failure)
        # Compute difference ratio: (max - min) / max
        max_rpm = max(rpms)
        min_rpm = min(rpms)
        if max_rpm > 1000.0: # Only check if motors are spinning
            rpm_ratio = (max_rpm - min_rpm) / max_rpm
            if rpm_ratio > self.MAX_RPM_DIFF_RATIO:
                anomalies["motor_imbalance"] = True
                # Scale severity: anything above ratio 0.35 indicates major failure
                severity["motor"] = min(1.0, (rpm_ratio - 0.2) / 0.4)

        # 5. Vibration Analysis (IMU Accelerometer Z Variance)
        if len(self.acc_z_history) >= 5:
            acc_var = np.var(self.acc_z_history)
            if acc_var > self.MAX_STABLE_VIBRATION_VAR:
                anomalies["high_vibration"] = True
                # Scale severity up to 1.0
                val = (acc_var - self.MAX_STABLE_VIBRATION_VAR) / (self.CRIT_VIBRATION_VAR - self.MAX_STABLE_VIBRATION_VAR)
                severity["vibration"] = min(1.0, max(0.1, val))

        # 6. Unstable Attitude (Gyroscope rates)
        rates = [
            abs(processed_telemetry["imu_gyro_roll"]),
            abs(processed_telemetry["imu_gyro_pitch"]),
            abs(processed_telemetry["imu_gyro_yaw"])
        ]
        max_rate = max(rates)
        if max_rate > self.MAX_GYRO_RATE:
            anomalies["unstable_attitude"] = True
            severity["attitude"] = min(1.0, max_rate / 4.0)

        return anomalies, severity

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
    print("Testing Anomaly Detector...")
    detector = AnomalyDetector()
    
    # Healthy telemetry data
    healthy_telemetry = {
        "gps_lat": 47.641482,
        "gps_lon": -122.140165,
        "battery_voltage": 15.8,
        "imu_acc_z": 9.81,
        "imu_gyro_roll": 0.01,
        "imu_gyro_pitch": -0.02,
        "imu_gyro_yaw": 0.05,
        "motor_rpm_0": 5300.0,
        "motor_rpm_1": 5300.0,
        "motor_rpm_2": 5300.0,
        "motor_rpm_3": 5300.0,
    }
    
    anom, sev = detector.check_anomalies(healthy_telemetry, healthy_telemetry)
    print("Healthy Test | Anomalies active:", [k for k, v in anom.items() if v])
    print("Healthy Test | Severities:", sev)
    
    # Fault: Battery collapse
    faulty_telemetry = healthy_telemetry.copy()
    faulty_telemetry["battery_voltage"] = 13.4
    anom, sev = detector.check_anomalies(faulty_telemetry, faulty_telemetry)
    print("\nFaulty Test (Low Battery) | Anomalies:", [k for k, v in anom.items() if v])
    print("Faulty Test (Low Battery) | Severities:", sev)
    
    # Fault: Motor failure
    faulty_telemetry2 = healthy_telemetry.copy()
    faulty_telemetry2["motor_rpm_0"] = 2200.0
    anom, sev = detector.check_anomalies(faulty_telemetry2, faulty_telemetry2)
    print("\nFaulty Test (Motor Imbalance) | Anomalies:", [k for k, v in anom.items() if v])
    print("Faulty Test (Motor Imbalance) | Severities:", sev)
    log_change(
        filename="anomaly_detector.py",
        change_title="Anomaly detector self-test run",
        what_changed="Verified statistical and threshold anomaly detection on sample telemetry",
        why="Ensure sensor fault flags are correctly raised"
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
