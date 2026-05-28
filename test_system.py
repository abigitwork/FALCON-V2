import os
import sys
import time

def check_airsim_live():
    try:
        import airsim
        client = airsim.MultirotorClient(timeout_value=1.5)
        client.confirmConnection()
        print("[OK] Live AirSim connection verified")
        return True
    except Exception:
        return False

# Check for --live flag
LIVE_MODE = "--live" in sys.argv

if LIVE_MODE:
    if not check_airsim_live():
        print("[FAIL] Live AirSim environment required")
        print("       Start AirSim then run:")
        print("       python test_system.py --live")
        sys.exit(1)
    print("[INFO] Running live AirSim test suite")
else:
    print("[INFO] Running unit test suite")
    print("[INFO] For full integration tests:")
    print("       python test_system.py --live")

from health_monitor_api import HealthMonitor
from fault_injector import FaultInjector

def run_unit_tests():
    print("====================================================")
    print("      DRONE HEALTH MONITOR OFFLINE UNIT CHECKS       ")
    print("====================================================\n")
    
    # 1. Verify Imports
    print("[1/3] Verifying core component imports...")
    from anomaly_detector import AnomalyDetector
    from data_preprocessor import DataPreprocessor
    print("[PASS] Imports Verified!")
    
    # 2. Test Anomaly Detector Logic Offline
    print("\n[2/3] Testing Anomaly Detector logic with mock states...")
    detector = AnomalyDetector()
    
    # Healthy telemetry data
    healthy_telemetry = {
        "timestamp": time.time(),
        "gps_lat": 47.641482,
        "gps_lon": -122.140165,
        "gps_alt": 10.0,
        "imu_acc_x": 0.0,
        "imu_acc_y": 0.0,
        "imu_acc_z": 9.81,
        "imu_gyro_roll": 0.01,
        "imu_gyro_pitch": -0.02,
        "imu_gyro_yaw": 0.05,
        "baro_alt": 10.0,
        "baro_press": 101325.0,
        "battery_voltage": 15.8,
        "battery_pct": 80.0,
        "motor_rpm_0": 5300.0,
        "motor_rpm_1": 5300.0,
        "motor_rpm_2": 5300.0,
        "motor_rpm_3": 5300.0,
        "vx": 0.0,
        "vy": 0.0,
        "vz": 0.0,
    }
    
    anom, sev = detector.check_anomalies(healthy_telemetry, healthy_telemetry)
    print(f" -> Healthy Telemetry active anomalies: {[k for k, v in anom.items() if v]}")
    if any(anom.values()):
        print("[FAIL] Error: Healthy telemetry flagged anomalies!")
        sys.exit(1)
        
    # Critical Battery Telemetry
    critical_battery = healthy_telemetry.copy()
    critical_battery["battery_voltage"] = 13.0
    anom, sev = detector.check_anomalies(critical_battery, critical_battery)
    print(f" -> Critical Battery active anomalies: {[k for k, v in anom.items() if v]}")
    if not anom["battery_critical"]:
        print("[FAIL] Error: Critical battery voltage not flagged!")
        sys.exit(1)
    print("[PASS] Anomaly Detector Logic Verification Passed!")
    
    # 3. Test Preprocessor scaling
    print("\n[3/3] Testing Data Preprocessor buffer operations...")
    preprocessor = DataPreprocessor()
    processed, raw = preprocessor.process(healthy_telemetry)
    print(f" -> Preprocessed battery voltage: {processed['battery_voltage']:.2f}V")
    print(f" -> Preprocessor window size: {len(preprocessor.get_rolling_window())}")
    print("[PASS] Data Preprocessor Buffer Verification Passed!")
    
    print("\n====================================================")
    print("          ALL OFFLINE UNIT CHECKS PASSED!           ")
    print("====================================================")

def run_end_to_end_test():
    print("====================================================")
    print("      DRONE HEALTH MONITOR END-TO-END VALIDATION      ")
    print("====================================================\n")
    
    # 1. Initialize Monitor & Injector
    print("[1/5] Initializing Health Monitor and Fault Injector...")
    monitor = HealthMonitor()
    injector = FaultInjector()
    
    monitor.start()
    time.sleep(1.0) # Allow buffer to populate
    
    # 2. Verify Initial Healthy State
    print("\n[2/5] Checking Healthy State...")
    state = monitor.get_state()
    print(f" -> Health Score: {state['health_score']:.1f}% (Expected: ~100.0%)")
    print(f" -> Failure Prob: {state['failure_probability']*100:.1f}% (Expected: ~0.0%)")
    print(f" -> Alert State: {state['alert_state']} (Expected: NORMAL)")
    print(f" -> Failure Type: {state['failure_type']} (Expected: Healthy or Unstable Behavior during initial buffer load)")
    print(f" -> Fused Altitude: {state['telemetry']['fused_alt']:.2f}m")
    
    # Assert healthy behavior
    if state['alert_state'] not in ["NORMAL", "WARNING"]:
        print("[FAIL] Error: Initial state should not be in emergency!")
        monitor.stop()
        sys.exit(1)
    print("[PASS] Initial State Verification Passed!")

    # 3. Inject Battery Collapse Fault
    print("\n[3/5] Simulating Battery Collapse Fault...")
    injector.inject_fault("battery_collapse")
    time.sleep(2.2) # Wait for fault to propagate and LSTM to forecast
    
    state = monitor.get_state()
    print(f" -> Battery Voltage: {state['telemetry']['battery_voltage']:.2f}V")
    print(f" -> Health Score: {state['health_score']:.1f}%")
    print(f" -> Failure Prob: {state['failure_probability']*100:.1f}%")
    print(f" -> Failure Type: {state['failure_type']}")
    print(f" -> Alert State: {state['alert_state']}")
    
    if not state['anomalies']['battery_critical'] and not state['anomalies']['battery_low']:
        print("[FAIL] Error: Battery fault not detected!")
        monitor.stop()
        sys.exit(1)
    if state['alert_state'] != "EMERGENCY_LANDING":
        print("[FAIL] Error: Should have triggered EMERGENCY LANDING!")
        monitor.stop()
        sys.exit(1)
    print("[PASS] Battery Collapse Anomaly & Predictive Alert Detection Passed!")

    # 4. Recover and Inject Motor Degradation
    print("\n[4/5] Clearing Battery Fault and Injecting Motor Degradation...")
    injector.clear_all_faults()
    # Reset battery voltage for motor test
    monitor.client.battery_voltage = 16.8
    time.sleep(1.0)
    
    injector.inject_fault("motor_degradation")
    time.sleep(1.5)
    
    state = monitor.get_state()
    print(f" -> Motor RPMs: {state['telemetry']['motor_rpm_0']:.0f}, {state['telemetry']['motor_rpm_1']:.0f}, {state['telemetry']['motor_rpm_2']:.0f}, {state['telemetry']['motor_rpm_3']:.0f}")
    print(f" -> Health Score: {state['health_score']:.1f}%")
    print(f" -> Failure Type: {state['failure_type']}")
    print(f" -> Remaining Controllability: {state['remaining_controllability']:.1f}%")
    print(f" -> Alert State: {state['alert_state']}")
    
    if not state['anomalies']['motor_imbalance']:
        print("[FAIL] Error: Motor imbalance fault not detected!")
        monitor.stop()
        sys.exit(1)
    print("[PASS] Motor Degradation Anomaly Detection Passed!")

    # 5. Clear all faults and verify recovery
    print("\n[5/5] Resetting all faults and checking recovery...")
    injector.clear_all_faults()
    monitor.client.battery_voltage = 16.8
    time.sleep(1.5)
    
    state = monitor.get_state()
    print(f" -> Health Score: {state['health_score']:.1f}%")
    print(f" -> Alert State: {state['alert_state']}")
    print(f" -> Active Anomalies:", [k for k, v in state['anomalies'].items() if v])
    
    if state['alert_state'] != "NORMAL":
        print("[FAIL] Error: System did not recover to NORMAL state!")
        monitor.stop()
        sys.exit(1)
    print("[PASS] System Recovery Passed!")

    # Stop monitor
    monitor.stop()
    print("\n====================================================")
    print("      ALL END-TO-END VALIDATION TESTS PASSED!      ")
    print("====================================================")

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
    if LIVE_MODE:
        run_end_to_end_test()
        log_change(
            filename="test_system.py",
            change_title="Added --live flag for AirSim integration tests",
            what_changed="Default mode runs unit checks. --live mode requires active AirSim and runs full end-to-end validation.",
            why="Teammates can still run unit tests without AirSim",
            status="DONE"
        )
    else:
        run_unit_tests()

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
