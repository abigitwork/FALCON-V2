import os
import sys
import time
import threading
import logging
import torch
import numpy as np

# Try to import FastAPI for REST API support
try:
    from fastapi import FastAPI
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

from drone_telemetry_client import DroneTelemetryClient
from data_preprocessor import DataPreprocessor
from anomaly_detector import AnomalyDetector
from health_model import load_or_init_model, run_forecast

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class HealthMonitor:
    """
    Centralized Core Engine for Sensor Fusion and Predictive Health Monitoring.
    Runs a background polling loop at 10Hz to:
    1. Stream telemetry from client (AirSim/Mock).
    2. Run Kalman Filter altitude fusion and preprocessing.
    3. Run anomaly detector (Threshold + Statistical).
    4. Run PyTorch LSTM inference (Time-series trajectory forecasting).
    5. Estimate failure probability, classification, and controllability.
    6. Compute a continuous Drone Health Score and generate alerts.
    7. Update Thread-Safe Fields
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(HealthMonitor, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, model_path=None):
        if self._initialized:
            return
        
        if model_path is None:
            model_path = os.path.join(BASE_DIR, "lstm_health_model.pth")
        
        try:
            self.client = DroneTelemetryClient()
        except ConnectionError as e:
            print(f"[FAIL] Cannot start health monitor: {e}")
            print("[INFO] Start AirSim (Blocks.exe or AirSimNH)")
            print("[INFO] Then run: python health_monitor_api.py")
            sys.exit(1)
        self.preprocessor = DataPreprocessor()
        self.anomaly_detector = AnomalyDetector()
        
        # Load prediction model
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model, self.is_model_fallback = load_or_init_model(model_path, self.device)
        
        # Monitor State Variables (Thread-Safe)
        self.state_lock = threading.Lock()
        self.latest_raw = {}
        self.latest_processed = {}
        self.active_anomalies = {}
        self.anom_severities = {}
        self.lstm_forecast = None
        
        self.health_score = 100.0
        self.failure_probability = 0.0
        self.failure_type = "Healthy"
        self.remaining_controllability = 100.0
        self.alert_state = "NORMAL"  # NORMAL, WARNING, EMERGENCY_LANDING
        
        # Threading control
        self.running = False
        self.monitor_thread = None
        self._initialized = True

    def start(self):
        """Starts the background 10Hz health monitoring loop."""
        with self.state_lock:
            if self.running:
                return
            self.running = True
            
        self.monitor_thread = threading.Thread(target=self._run, daemon=True)
        self.monitor_thread.start()
        logging.info("Drone Health Monitor background thread started.")

    def stop(self):
        """Stops the background loop."""
        with self.state_lock:
            self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        logging.info("Drone Health Monitor background thread stopped.")

    def _run(self):
        dt = 0.1  # 10Hz
        while True:
            with self.state_lock:
                if not self.running:
                    break
                    
            start_time = time.time()
            try:
                self._step()
            except Exception as e:
                logging.error(f"Error in health monitor step: {e}", exc_info=True)
                
            elapsed = time.time() - start_time
            sleep_time = max(0.005, dt - elapsed)
            time.sleep(sleep_time)

    def _step(self):
        """Single processing step of telemetry and health scoring."""
        # 1. Fetch raw telemetry
        raw = self.client.get_telemetry()
        
        # 2. Preprocess & Fuse Sensors (Kalman Filter)
        processed, _ = self.preprocessor.process(raw)
        
        # 3. Detect Anomalies (Threshold & Stats)
        anomalies, severities = self.anomaly_detector.check_anomalies(processed, raw)
        
        # 4. Predict Future Trajectory via LSTM
        rolling_window = self.preprocessor.get_rolling_window()
        forecast = run_forecast(
            self.model,
            self.is_model_fallback,
            rolling_window,
            self.preprocessor,
            processed,
            self.device
        )
        
        # 5. Evaluate Forecast (Check if predicted values cross critical safety boundaries)
        forecast_anom_count = 0
        forecast_max_sev = 0.0
        
        # We check forecasted battery and motor RPMs
        # Retrieve feature indices
        batt_idx = self.preprocessor.feature_names.index("battery_voltage")
        rpm_indices = [self.preprocessor.feature_names.index(f"motor_rpm_{i}") for i in range(4)]
        alt_idx = self.preprocessor.feature_names.index("fused_alt")
        
        for step in range(forecast.shape[0]):
            pred_v = forecast[step, batt_idx]
            pred_alt = forecast[step, alt_idx]
            pred_rpms = [forecast[step, r_idx] for r_idx in rpm_indices]
            
            # Predict battery collapse
            if pred_v < self.anomaly_detector.MIN_BATTERY_VOLTAGE_CRIT:
                forecast_anom_count += 1
                forecast_max_sev = max(forecast_max_sev, 1.0)
            elif pred_v < self.anomaly_detector.MIN_BATTERY_VOLTAGE_LOW:
                forecast_anom_count += 1
                forecast_max_sev = max(forecast_max_sev, 0.6)
                
            # Predict crash/altitude loss (during flight)
            if processed["fused_alt"] > 2.0 and pred_alt < 0.8:
                forecast_anom_count += 1
                forecast_max_sev = max(forecast_max_sev, 1.0)
                
            # Predict motor failure (imbalance)
            max_rpm = max(pred_rpms)
            min_rpm = min(pred_rpms)
            if max_rpm > 1000.0:
                pred_rpm_ratio = (max_rpm - min_rpm) / max_rpm
                if pred_rpm_ratio > self.anomaly_detector.MAX_RPM_DIFF_RATIO:
                    forecast_anom_count += 1
                    forecast_max_sev = max(forecast_max_sev, 0.9)

        # 6. Calculate Metrics (Health Score, Failure Probability, Controllability)
        # Weights for active anomalies
        weights = {
            "battery": 0.40,
            "gps": 0.25,
            "motor": 0.50,
            "vibration": 0.20,
            "attitude": 0.40
        }
        
        # Base penalty from current active anomalies
        penalty = 0.0
        for key, weight in weights.items():
            penalty += weight * severities[key]
            
        # Scale penalty to 0-100
        current_health = 100.0 - min(80.0, penalty * 100.0)
        
        # Failure probability combines current active anomalies and LSTM forecasted warnings
        # P = current max severity + future trend severity weighted by prediction confidence
        max_current_sev = max(severities.values())
        lstm_risk = (forecast_anom_count / forecast.shape[0]) * forecast_max_sev
        
        # Blend: 60% current, 40% future predictive risk
        failure_prob = 0.60 * max_current_sev + 0.40 * lstm_risk
        failure_prob = np.clip(failure_prob, 0.0, 1.0)
        
        # Deduct health score based on predictive risk as well
        health_score = current_health - (lstm_risk * 15.0)
        health_score = float(np.clip(health_score, 0.0, 100.0))
        
        # Classify Failure Type
        fail_type = "Healthy"
        if anomalies["battery_critical"] or (severities["battery"] > 0.8):
            fail_type = "Battery Collapse"
        elif anomalies["motor_imbalance"] or (severities["motor"] > 0.7):
            fail_type = "Motor Degradation"
        elif anomalies["gps_loss"] or anomalies["gps_spoofing"]:
            fail_type = "GPS Spoofing/Loss"
        elif anomalies["high_vibration"] and severities["vibration"] > 0.8:
            fail_type = "Unstable Vibration"
        elif anomalies["unstable_attitude"] or severities["attitude"] > 0.6:
            fail_type = "Attitude Loss"
        elif max_current_sev > 0.1 or lstm_risk > 0.1:
            fail_type = "Unstable Behavior"
            
        # Estimate Remaining Controllability
        controllability = 100.0
        if fail_type == "Battery Collapse":
            controllability = max(0.0, 100.0 - (severities["battery"] * 100.0))
        elif fail_type == "Motor Degradation":
            # Quadrotors cannot hover with 1 failed motor, controllability drops to ~30-40%
            controllability = max(35.0, 100.0 - (severities["motor"] * 85.0))
        elif fail_type == "GPS Spoofing/Loss":
            # Altitude-hold works, but position-hold is lost
            controllability = 70.0
        elif fail_type == "Unstable Vibration":
            controllability = max(50.0, 100.0 - (severities["vibration"] * 40.0))
        elif fail_type == "Attitude Loss":
            controllability = max(20.0, 100.0 - (severities["attitude"] * 90.0))
            
        # Determine Alert State
        alert = "NORMAL"
        if health_score < 45.0 or fail_type in ["Battery Collapse", "Motor Degradation"]:
            alert = "EMERGENCY_LANDING"
        elif health_score < 75.0:
            alert = "WARNING"
            
        # 7. Update Thread-Safe Fields
        with self.state_lock:
            self.latest_raw = raw
            self.latest_processed = processed
            self.active_anomalies = anomalies
            self.anom_severities = severities
            self.lstm_forecast = forecast
            
            self.health_score = health_score
            self.failure_probability = float(failure_prob)
            self.failure_type = fail_type
            self.remaining_controllability = float(controllability)
            self.alert_state = alert

    def get_state(self):
        """Returns a snapshot of the current state for API consumers."""
        with self.state_lock:
            return {
                "health_score": self.health_score,
                "failure_probability": self.failure_probability,
                "failure_type": self.failure_type,
                "remaining_controllability": self.remaining_controllability,
                "alert_state": self.alert_state,
                "anomalies": self.active_anomalies,
                "severities": self.anom_severities,
                "telemetry": self.latest_processed,
                "raw_telemetry": self.latest_raw,
                "forecast": self.lstm_forecast.tolist() if self.lstm_forecast is not None else [],
                "module_version": "1.0.0",
                "status": "ONLINE"
            }

# FastAPI REST Server Setup
if FASTAPI_AVAILABLE:
    app = FastAPI(title="Autonomous Drone Emergency Landing - Health Monitor API")

    @app.get("/health")
    def get_health_status():
        """Endpoint queried by Decision Engine (Sruthy) or Dashboard (Sijadh)."""
        monitor = HealthMonitor()
        return monitor.get_state()

    @app.get("/airsim_status")
    def get_airsim_status():
        try:
            import airsim
            client = airsim.MultirotorClient()
            client.confirmConnection()
            return {"airsim_connected": True, "status": "CONNECTED"}
        except Exception as e:
            return {"airsim_connected": False, "status": "DISCONNECTED", "reason": str(e)}

    @app.post("/inject_fault")
    def inject_fault(payload: dict):
        fault_name = payload.get("fault_name")
        monitor = HealthMonitor()
        monitor.client.inject_fault(fault_name, True)
        return {"status": "success", "fault": fault_name}

    @app.post("/clear_fault")
    def clear_fault(payload: dict):
        fault_name = payload.get("fault_name")
        monitor = HealthMonitor()
        monitor.client.inject_fault(fault_name, False)
        return {"status": "success", "fault": fault_name}

    @app.post("/clear_all_faults")
    def clear_all_faults():
        monitor = HealthMonitor()
        monitor.client.clear_all_faults()
        return {"status": "success"}
else:
    app = None

def run_api_server(host=None, port=None):
    """Launches FastAPI REST API Server in a blocking loop."""
    if not FASTAPI_AVAILABLE:
        logging.error("FastAPI or Uvicorn not installed. Cannot start HTTP API server.")
        return
    
    # Load dynamic config if not provided
    if host is None or port is None:
        try:
            import config
            from urllib.parse import urlparse
            health_url = config.MODULE_APIS["health"]["url"]
            parsed = urlparse(health_url)
            host = host or parsed.hostname or "127.0.0.1"
            port = port or parsed.port or 8000
        except ImportError:
            host = host or "127.0.0.1"
            port = port or 8000

    logging.info(f"Starting API Server at http://{host}:{port}")
    uvicorn.run(app, host=host, port=port, log_level="warning")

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
    import logging
    logging.basicConfig(level=logging.INFO, 
        format="%(asctime)s [%(levelname)s] %(message)s")
    
    print("=== FALCON Health Monitor API ===")
    print("Starting Drone Health Monitor...")
    
    monitor = HealthMonitor()
    monitor.start()
    
    # Resolve host and port dynamically from config
    try:
        import config
        from urllib.parse import urlparse
        health_url = config.MODULE_APIS["health"]["url"]
        parsed = urlparse(health_url)
        resolved_host = parsed.hostname or "127.0.0.1"
        resolved_port = parsed.port or 8000
    except ImportError:
        resolved_host = "127.0.0.1"
        resolved_port = 8000
        health_url = f"http://{resolved_host}:{resolved_port}/health"

    print(f"Monitor running. Starting API server at http://{resolved_host}:{resolved_port}")
    print(f"Dashboard endpoint: {health_url}")
    print("Press CTRL+C to stop.")
    
    log_change(
        filename="health_monitor_api.py",
        change_title="API server started",
        what_changed="Switched __main__ from self-test to persistent uvicorn server",
        why="Dashboard needs /health endpoint to stay alive for polling"
    )
    run_api_server(host=resolved_host, port=resolved_port)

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
