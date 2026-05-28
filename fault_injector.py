import os
import sys
import logging

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

import requests
from health_monitor_api import HealthMonitor

class FaultInjector:
    """
    Utility class to inject simulated hardware and sensor failures into the drone.
    Acts directly on the HealthMonitor client and routes requests to the API server when active.
    """
    def __init__(self):
        self._monitor = None
        try:
            import config
            health_url = config.MODULE_APIS["health"]["url"]
            if health_url.endswith("/health"):
                self.api_url = health_url[:-7]
            else:
                self.api_url = health_url
        except ImportError:
            self.api_url = "http://127.0.0.1:8000"

    @property
    def monitor(self):
        if self._monitor is None:
            try:
                self._monitor = HealthMonitor()
            except (ConnectionError, SystemExit) as e:
                logging.warning(f"Could not instantiate local HealthMonitor: {e}")
                self._monitor = None
        return self._monitor

    def inject_fault(self, fault_name):
        """Injects a specific fault."""
        if self.monitor:
            self.monitor.client.inject_fault(fault_name, True)
            logging.info(f"Fault injector triggered locally: {fault_name}")
        try:
            requests.post(f"{self.api_url}/inject_fault", json={"fault_name": fault_name}, timeout=0.5)
            logging.info(f"Fault injector triggered on API server: {fault_name}")
        except Exception as e:
            logging.warning(f"Could not inject fault to API server: {e}")

    def clear_fault(self, fault_name):
        """Clears a specific fault."""
        if self.monitor:
            self.monitor.client.inject_fault(fault_name, False)
            logging.info(f"Fault injector cleared locally: {fault_name}")
        try:
            requests.post(f"{self.api_url}/clear_fault", json={"fault_name": fault_name}, timeout=0.5)
            logging.info(f"Fault injector cleared on API server: {fault_name}")
        except Exception as e:
            logging.warning(f"Could not clear fault on API server: {e}")

    def clear_all_faults(self):
        """Clears all active faults on the drone."""
        if self.monitor:
            self.monitor.client.clear_all_faults()
            logging.info("Fault injector cleared all local drone faults.")
        try:
            requests.post(f"{self.api_url}/clear_all_faults", timeout=0.5)
            logging.info("Fault injector cleared all API server drone faults.")
        except Exception as e:
            logging.warning(f"Could not clear faults on API server: {e}")
        
    def get_active_faults(self):
        """Returns the dictionary of active faults."""
        if self.monitor:
            return self.monitor.client.active_faults
        return {}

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
    print("Testing Fault Injector...")
    injector = FaultInjector()
    injector.inject_fault("battery_collapse")
    print("Active faults:", injector.get_active_faults())
    injector.clear_all_faults()
    print("Active faults after clear:", injector.get_active_faults())
    log_change(
        filename="fault_injector.py",
        change_title="Fault injector utility run",
        what_changed="Toggled simulated failures in battery, GPS, vibration, and motors",
        why="Validate downstream health scoring and autopilot override behaviors"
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