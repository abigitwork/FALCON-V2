import os
import sys
import csv
import time
from drone_telemetry_client import DroneTelemetryClient
from data_preprocessor import DataPreprocessor

def generate_flight_log(filename, duration_sec, fault_type=None, fault_start_time=15.0):
    """
    Generates a flight log dataset by running the DroneTelemetryClient and DataPreprocessor.
    Exposes fault injections to create clean labels for model training.
    """
    print(f"Generating flight log: {filename} (Duration: {duration_sec}s, Fault: {fault_type})")
    
    # Force use of mock simulator to ensure predictable data generation
    client = DroneTelemetryClient(use_mock=True)
    preprocessor = DataPreprocessor()
    
    # Output headers
    headers = [
        "timestamp",
        "local_x", "local_y", "fused_alt", "fused_vz",
        "imu_acc_x", "imu_acc_y", "imu_acc_z",
        "imu_gyro_roll", "imu_gyro_pitch", "imu_gyro_yaw",
        "battery_voltage", "battery_pct",
        "motor_rpm_0", "motor_rpm_1", "motor_rpm_2", "motor_rpm_3",
        "vx", "vy", "vz",
        "fault_label" # Label for training classification or analysis
    ]
    
    # Mapping of fault string to integer code
    fault_codes = {
        "none": 0,
        "battery_collapse": 1,
        "motor_degradation": 2,
        "gps_spoofing": 3,
        "gps_loss": 4,
        "unstable_vibration": 5
    }
    
    label_code = fault_codes.get(fault_type if fault_type else "none", 0)
    
    # We run the simulation in a fast-forward loop (not real-time sleep) to generate files instantly!
    # To do this, we'll patch time.time inside our client loop or simply step the physics.
    # In our client, we used `self.mock_time = time.time()`.
    # Let's override the mock time inside our client to step it precisely by 0.1s.
    
    client.mock_time = 0.0
    preprocessor.dt = 0.1
    
    steps = int(duration_sec * 10) # 10 Hz
    
    os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else ".", exist_ok=True)
    
    with open(filename, mode='w', newline='', encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        
        for step in range(steps):
            sim_time = step * 0.1
            client.mock_time = sim_time
            
            # Check fault injection schedule
            active_label = 0
            if fault_type and sim_time >= fault_start_time:
                client.inject_fault(fault_type, True)
                active_label = label_code
            else:
                client.clear_all_faults()
                
            # Get telemetry (automatically runs mock physics)
            raw = client.get_telemetry()
            
            # Run through preprocessor to get fused and local variables
            proc, _ = preprocessor.process(raw)
            
            # Assemble row
            row = [
                sim_time,
                proc["local_x"], proc["local_y"], proc["fused_alt"], proc["fused_vz"],
                proc["imu_acc_x"], proc["imu_acc_y"], proc["imu_acc_z"],
                proc["imu_gyro_roll"], proc["imu_gyro_pitch"], proc["imu_gyro_yaw"],
                proc["battery_voltage"], proc["battery_pct"],
                proc["motor_rpm_0"], proc["motor_rpm_1"], proc["motor_rpm_2"], proc["motor_rpm_3"],
                proc["vx"], proc["vy"], proc["vz"],
                active_label
            ]
            writer.writerow(row)
            
    print(f"File '{filename}' generated successfully.")

def generate_full_dataset():
    """
    Generates training and validation flight logs for all scenarios.
    """
    datasets = [
        # Training Logs
        ("data/train_healthy.csv", 1200, None, 0.0),
        ("data/train_battery.csv", 100, "battery_collapse", 30.0),
        ("data/train_motor.csv", 100, "motor_degradation", 30.0),
        ("data/train_gps_loss.csv", 100, "gps_loss", 30.0),
        ("data/train_gps_spoof.csv", 100, "gps_spoofing", 30.0),
        ("data/train_vibration.csv", 100, "unstable_vibration", 30.0),
        
        # Validation Logs
        ("data/val_healthy.csv", 400, None, 0.0),
        ("data/val_battery.csv", 50, "battery_collapse", 15.0),
        ("data/val_motor.csv", 50, "motor_degradation", 15.0),
        ("data/val_gps_loss.csv", 50, "gps_loss", 15.0),
        ("data/val_vibration.csv", 50, "unstable_vibration", 15.0)
    ]
    
    print("Starting flight simulation dataset generation...")
    for filename, duration, fault, fault_start in datasets:
        generate_flight_log(filename, duration, fault, fault_start)
    print("Dataset generation completed! All logs saved in 'data/' directory.")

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
    generate_full_dataset()
    log_change(
        filename="generate_dataset.py",
        change_title="Dataset generation completed",
        what_changed="Created synthetic flight datasets under data/ directory",
        why="Provide healthy and faulty time-series files for training LSTM models"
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
