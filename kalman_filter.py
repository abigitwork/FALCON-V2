import os
import sys
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class AltitudeKalmanFilter:
    """
    1D Kalman Filter for Altitude and Vertical Velocity Estimation.
    Fuses:
    - IMU z-axis acceleration (control input/prediction)
    - Barometer altitude (measurement update)
    - GPS altitude (measurement update)
    
    State vector x = [altitude (m), vertical_velocity (m/s)]^T
    """
    def __init__(self, dt=0.1, process_noise_acc=0.5, measurement_noise_baro=1.0, measurement_noise_gps=3.0):
        self.dt = dt
        
        # State vector: [altitude, velocity]
        self.x = np.zeros((2, 1))
        
        # State covariance matrix
        self.P = np.eye(2) * 10.0
        
        # Transition matrix A
        self.A = np.array([
            [1.0, self.dt],
            [0.0, 1.0]
        ])
        
        # Control input matrix B
        self.B = np.array([
            [0.5 * (self.dt ** 2)],
            [self.dt]
        ])
        
        # Measurement matrix H for single measurement updates
        self.H = np.array([[1.0, 0.0]])
        
        # Process covariance Q (based on accelerometer noise)
        # G = [0.5*dt^2, dt]^T
        G = np.array([[0.5 * (self.dt ** 2)], [self.dt]])
        self.Q = G @ G.T * (process_noise_acc ** 2)
        
        # Measurement noise covariance
        self.R_baro = np.array([[measurement_noise_baro ** 2]])
        self.R_gps = np.array([[measurement_noise_gps ** 2]])

    def initialize(self, initial_altitude):
        """Initializes the filter state with a known altitude."""
        self.x = np.array([[initial_altitude], [0.0]])
        self.P = np.eye(2) * 2.0
        
    def predict(self, acc_z):
        """
        Prediction step using z-axis acceleration.
        Note: acc_z should be the net vertical acceleration in m/s^2 (gravity-compensated, positive upwards).
        """
        # x_k|k-1 = A * x_k-1|k-1 + B * u
        self.x = self.A @ self.x + self.B * acc_z
        
        # P_k|k-1 = A * P_k-1|k-1 * A^T + Q
        self.P = self.A @ self.P @ self.A.T + self.Q
        
        return self.x[0, 0], self.x[1, 0]

    def update_baro(self, z_baro):
        """Update step using Barometer measurement."""
        return self._update(z_baro, self.R_baro)

    def update_gps(self, z_gps):
        """Update step using GPS Altitude measurement."""
        # GPS is typically less accurate/noisier than Barometer in short term
        return self._update(z_gps, self.R_gps)

    def _update(self, z_meas, R):
        """Generic Kalman update step for scalar altitude measurements."""
        # Innovation y = z - H * x
        y = z_meas - (self.H @ self.x)[0, 0]
        
        # Innovation covariance S = H * P * H^T + R
        S = self.H @ self.P @ self.H.T + R
        
        # Kalman Gain K = P * H^T * S^-1
        K = self.P @ self.H.T / S[0, 0]
        
        # Updated state estimation x = x + K * y
        self.x = self.x + K * y
        
        # Updated state covariance P = (I - K * H) * P
        I = np.eye(2)
        self.P = (I - K @ self.H) @ self.P
        
        return self.x[0, 0], self.x[1, 0]

    def get_state(self):
        """Returns the current state: (altitude, velocity)."""
        return self.x[0, 0], self.x[1, 0]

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
    # Test script simulating flying up at 1m/s
    print("Testing Kalman Filter Fusion...")
    kf = AltitudeKalmanFilter(dt=0.1)
    kf.initialize(initial_altitude=0.0)
    
    true_alt = 0.0
    for step in range(20):
        # Drone accelerates up then hovers
        if step < 10:
            true_acc = 1.0
        else:
            true_acc = 0.0
            
        true_alt += kf.dt * (step * 0.1 if step < 10 else 1.0)
        
        # Noisy sensor inputs
        noisy_acc = true_acc + np.random.normal(0.0, 0.2)
        noisy_baro = true_alt + np.random.normal(0.0, 0.5)
        noisy_gps = true_alt + np.random.normal(0.0, 1.5)
        
        # Predict step
        pred_alt, pred_vel = kf.predict(noisy_acc)
        
        # Update step
        kf.update_baro(noisy_baro)
        
        # Update GPS every second step
        if step % 2 == 0:
            kf.update_gps(noisy_gps)
            
        filt_alt, filt_vel = kf.get_state()
        print(f"Step {step:02d} | True: {true_alt:.2f}m | Noisy Baro: {noisy_baro:.2f}m | Filtered: {filt_alt:.2f}m | Vel: {filt_vel:.2f}m/s")
    log_change(
        filename="kalman_filter.py",
        change_title="Kalman filter estimation run",
        what_changed="Fused barometric altitude and vertical speed using Kalman gain",
        why="Filter out high-frequency noise from raw altitude readings"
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