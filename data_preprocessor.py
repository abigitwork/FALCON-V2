import os
import sys
import time
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from collections import deque
from kalman_filter import AltitudeKalmanFilter

class DataPreprocessor:
    """
    Data Preprocessor and Sensor Fusion Pipeline.
    Responsible for:
    - Fusing Baro, GPS, and IMU via Kalman Filter.
    - Converting GPS Lat/Lon to local coordinates relative to a home position.
    - Scaling and normalizing telemetry variables.
    - Maintaining a rolling history buffer for LSTM inputs.
    """
    def __init__(self, buffer_size=30, dt=0.1):
        self.buffer_size = buffer_size
        self.dt = dt
        self.buffer = deque(maxlen=buffer_size)
        
        # Kalman filter for altitude fusion
        self.kf = AltitudeKalmanFilter(dt=dt)
        self.kf_initialized = False
        
        # GPS Origin (set on the first valid GPS reading)
        self.gps_origin_lat = None
        self.gps_origin_lon = None
        
        # Feature names in order for scaling
        self.feature_names = [
            "local_x", "local_y", "fused_alt", "fused_vz",
            "imu_acc_x", "imu_acc_y", "imu_acc_z",
            "imu_gyro_roll", "imu_gyro_pitch", "imu_gyro_yaw",
            "battery_voltage", "battery_pct",
            "motor_rpm_0", "motor_rpm_1", "motor_rpm_2", "motor_rpm_3",
            "vx", "vy", "vz"
        ]
        
        # Standardization parameters (mean, std) for neural network inputs
        # Built from healthy baseline profiles
        self.scaler_params = {
            "local_x": (0.0, 10.0),
            "local_y": (0.0, 10.0),
            "fused_alt": (10.0, 5.0),
            "fused_vz": (0.0, 2.0),
            "imu_acc_x": (0.0, 1.0),
            "imu_acc_y": (0.0, 1.0),
            "imu_acc_z": (0.0, 1.5),
            "imu_gyro_roll": (0.0, 0.5),
            "imu_gyro_pitch": (0.0, 0.5),
            "imu_gyro_yaw": (0.0, 0.5),
            "battery_voltage": (15.0, 1.5),
            "battery_pct": (50.0, 30.0),
            "motor_rpm_0": (5300.0, 1000.0),
            "motor_rpm_1": (5300.0, 1000.0),
            "motor_rpm_2": (5300.0, 1000.0),
            "motor_rpm_3": (5300.0, 1000.0),
            "vx": (0.0, 3.0),
            "vy": (0.0, 3.0),
            "vz": (0.0, 2.0),
        }

    def process(self, raw_telemetry):
        """
        Processes a raw telemetry record, performs sensor fusion, converts coords,
        normalizes data, and appends to the rolling window buffer.
        
        Returns:
            processed_dict (dict): Denoised and fused telemetry dict (unscaled)
            normalized_array (np.array): Normalized array of shape (len(feature_names),)
        """
        # 1. Initialize GPS reference location
        lat = raw_telemetry["gps_lat"]
        lon = raw_telemetry["gps_lon"]
        
        # Check if GPS signal is present (not 0.0 or nan)
        if lat != 0.0 and lon != 0.0 and (self.gps_origin_lat is None):
            self.gps_origin_lat = lat
            self.gps_origin_lon = lon
            
        if self.gps_origin_lat is not None and lat != 0.0:
            # Convert degrees to local meters (1 deg lat ~ 111111m, 1 deg lon ~ 111111 * cos(lat) m)
            # Assuming cos(lat) ~ cos(47.64) = 0.673
            local_y = (lat - self.gps_origin_lat) * 111111.0
            local_x = (lon - self.gps_origin_lon) * 111111.0 * 0.673
        else:
            # In case of GPS loss, use last known or 0
            local_x, local_y = 0.0, 0.0

        # 2. Kalman Altitude Fusion
        gps_alt = raw_telemetry["gps_alt"]
        baro_alt = raw_telemetry["baro_alt"]
        acc_z_raw = raw_telemetry["imu_acc_z"]
        
        # Compensate raw z-acceleration for gravity (subtracting g = 9.81 from acceleration z-axis,
        # where positive is up, or handling it according to orientation)
        # Note: accelerometer readings point upwards when at rest (approx 9.81m/s^2), so net dynamic acceleration
        # is raw_acc_z - 9.81
        net_acc_z = acc_z_raw - 9.81
        
        if not self.kf_initialized:
            # Initialize with Barometer
            self.kf.initialize(baro_alt if baro_alt != 0.0 else gps_alt)
            self.kf_initialized = True
            
        # Predict step
        self.kf.predict(net_acc_z)
        
        # Measurement update steps
        if baro_alt != 0.0:
            self.kf.update_baro(baro_alt)
        if lat != 0.0 and gps_alt != 0.0:
            self.kf.update_gps(gps_alt)
            
        fused_alt, fused_vz = self.kf.get_state()

        # 3. Assemble clean processed state dictionary
        processed = {
            "timestamp": raw_telemetry["timestamp"],
            "local_x": local_x,
            "local_y": local_y,
            "fused_alt": fused_alt,
            "fused_vz": fused_vz,
            "imu_acc_x": raw_telemetry["imu_acc_x"],
            "imu_acc_y": raw_telemetry["imu_acc_y"],
            "imu_acc_z": raw_telemetry["imu_acc_z"],
            "imu_gyro_roll": raw_telemetry["imu_gyro_roll"],
            "imu_gyro_pitch": raw_telemetry["imu_gyro_pitch"],
            "imu_gyro_yaw": raw_telemetry["imu_gyro_yaw"],
            "battery_voltage": raw_telemetry["battery_voltage"],
            "battery_pct": raw_telemetry["battery_pct"],
            "motor_rpm_0": raw_telemetry["motor_rpm_0"],
            "motor_rpm_1": raw_telemetry["motor_rpm_1"],
            "motor_rpm_2": raw_telemetry["motor_rpm_2"],
            "motor_rpm_3": raw_telemetry["motor_rpm_3"],
            "vx": raw_telemetry["vx"],
            "vy": raw_telemetry["vy"],
            "vz": raw_telemetry["vz"],
        }

        # 4. Standardize (Normalize)
        norm_values = []
        for name in self.feature_names:
            val = processed[name]
            mean, std = self.scaler_params[name]
            norm_val = (val - mean) / std
            norm_values.append(norm_val)
            
        norm_array = np.array(norm_values, dtype=np.float32)
        
        # Append normalized state to rolling window buffer
        self.buffer.append(norm_array)
        
        return processed, norm_array

    def get_rolling_window(self):
        """
        Returns the rolling window buffer.
        If the buffer is not yet full, it pads it by repeating the earliest frame.
        
        Returns:
            np.ndarray: shape (1, buffer_size, num_features) suitable for LSTM
        """
        if not self.buffer:
            return np.zeros((1, self.buffer_size, len(self.feature_names)), dtype=np.float32)
            
        frames = list(self.buffer)
        while len(frames) < self.buffer_size:
            frames.insert(0, frames[0]) # Pad front with copies
            
        # Shape: (1, seq_len, num_features)
        return np.expand_dims(np.array(frames, dtype=np.float32), axis=0)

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
    from drone_telemetry_client import DroneTelemetryClient
    import time
    
    print("Testing Preprocessor Pipeline...")
    client = DroneTelemetryClient(use_mock=True)
    preprocessor = DataPreprocessor(buffer_size=5)
    
    for i in range(7):
        raw = client.get_telemetry()
        proc, norm = preprocessor.process(raw)
        print(f"Step {i} | Fused Alt: {proc['fused_alt']:.2f}m (Raw baro: {raw['baro_alt']:.2f}m) | Norm Motor0: {norm[12]:.2f}")
        time.sleep(0.1)
        
    window = preprocessor.get_rolling_window()
    print("Rolling Window shape:", window.shape)
    log_change(
        filename="data_preprocessor.py",
        change_title="Data preprocessor verification run",
        what_changed="Ran Kalman filter and windowed scaling on telemetry inputs",
        why="Format raw telemetry for consumption by LSTM model"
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