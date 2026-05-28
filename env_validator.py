import os, time
from config import AIRSIM_ENVIRONMENTS

class EnvironmentValidator:

    def validate_airsim_connection(self):
        try:
            import airsim
            client = airsim.MultirotorClient()
            client.confirmConnection()
            return True, "AirSim connected OK"
        except Exception as e:
            return False, f"AirSim not running: {e}"

    def detect_active_environment(self):
        try:
            import airsim
            client = airsim.MultirotorClient()
            objects = client.simListSceneObjects()
            if any("Building" in o for o in objects):
                return "CityEnviron"
            elif any("House" in o for o in objects):
                return "AirSimNH"
            elif any("Tree" in o for o in objects):
                return "AbandonedPark"
            elif any("Ocean" in o or "Water" in o
                    for o in objects):
                return "Coastline"
            else:
                return "Blocks"
        except:
            return "Unknown"

    def validate_sensors(self):
        results = {}
        try:
            import airsim
            client = airsim.MultirotorClient()
            client.confirmConnection()
            try:
                client.getImuData()
                results["IMU"] = "OK"
            except:
                results["IMU"] = "FAIL"
            try:
                client.getGpsData()
                results["GPS"] = "OK"
            except:
                results["GPS"] = "FAIL"
            try:
                client.getBarometerData()
                results["Barometer"] = "OK"
            except:
                results["Barometer"] = "FAIL"
            try:
                client.getMultirotorState()
                results["Motors"] = "OK"
            except:
                results["Motors"] = "FAIL"
            try:
                imgs = client.simGetImages([
                    airsim.ImageRequest(
                        "front_center",
                        airsim.ImageType.Scene,
                        False, False)
                ])
                results["Camera"] = "OK" if imgs else "FAIL"
            except:
                results["Camera"] = "FAIL"
        except Exception as e:
            return {"Error": str(e)}
        return results

    def get_environment_warnings(self, env_name):
        warnings = []
        env = AIRSIM_ENVIRONMENTS.get(env_name, {})
        if not env.get("has_obstacles"):
            warnings.append(
                "No obstacles - CV detection limited")
        if not env.get("has_water"):
            warnings.append(
                "No water - water_detected always False")
        if env.get("size_mb", 0) > 1500:
            warnings.append(
                "Large environment - needs 8GB+ RAM")
        if env.get("cv_quality") == "very high":
            warnings.append(
                "GPU recommended for smooth rendering")
        return warnings

    def full_report(self):
        connected, msg = self.validate_airsim_connection()
        env_name = self.detect_active_environment()
        sensors = self.validate_sensors() if connected else {}
        warnings = self.get_environment_warnings(env_name)
        return {
            "connected": connected,
            "connection_msg": msg,
            "detected_environment": env_name,
            "sensors": sensors,
            "warnings": warnings,
            "environment_info": AIRSIM_ENVIRONMENTS.get(
                env_name, {})
        }

if __name__ == "__main__":
    v = EnvironmentValidator()
    report = v.full_report()
    print(f"AirSim: {report.get('connection_msg')}")
    print(f"Environment: {report.get('detected_environment')}")
    print(f"Sensors: {report.get('sensors')}")
    for w in report.get("warnings", []):
        print(f"  [WARN] {w}")
