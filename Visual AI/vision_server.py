import os
import sys
import time

# Set HuggingFace cache to local project folder before importing transformers (in segmenter)
_root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _root_path not in sys.path:
    sys.path.insert(0, _root_path)

_models_cache = os.path.join(_root_path, "models_cache")
os.environ["TRANSFORMERS_CACHE"] = _models_cache
os.environ["HF_HOME"] = _models_cache

import cv2
import base64
import random
import numpy as np
from PIL import Image
from fastapi import FastAPI
import uvicorn
import threading

# Imports from visual_ai
from visual_ai.segmenter import load_model, segment_frame, find_safe_zones, get_landing_target

app = FastAPI(title="FALCON Vision Guidance API Wrapper")

# Hazard classes (YOLOv8 COCO labels)
HAZARD_CLASSES = {
    0: ("person", "danger"),
    15: ("bird", "warning"), 16: ("cat", "warning"), 17: ("dog", "warning"),
    18: ("horse", "danger"), 19: ("sheep", "warning"), 20: ("cow", "danger"),
    21: ("elephant", "danger"), 22: ("bear", "danger"), 23: ("zebra", "danger"),
    1: ("bicycle", "warning"), 2: ("car", "danger"), 3: ("motorcycle", "warning"),
    5: ("bus", "danger"), 6: ("train", "danger"), 7: ("truck", "danger"),
    9: ("traffic light", "warning"), 11: ("stop sign", "warning"),
    56: ("chair", "warning"), 57: ("couch", "warning"),
    60: ("dining table", "warning"), 63: ("laptop", "warning"),
}

COLORS = {
    "danger":  (255, 50,  50),   # red (RGB)
    "warning": (255, 165, 0),    # orange (RGB)
    "safe":    (0,   255, 136),  # green (RGB)
}

# AirSim IP / Connection (resolved dynamically from config)
try:
    import config
    AIRSIM_IP = getattr(config, "HOST", "127.0.0.1")
except Exception:
    AIRSIM_IP = "127.0.0.1"
client = None
airsim_connected = False
yolo_model = None

LAST_CONNECTION_ATTEMPT = 0.0
CONNECTION_COOLDOWN = 15.0 # seconds

def connect_airsim():
    global client, airsim_connected, LAST_CONNECTION_ATTEMPT
    LAST_CONNECTION_ATTEMPT = time.time()
    try:
        import airsim
        client = airsim.MultirotorClient(ip=AIRSIM_IP, timeout_value=1)
        client.confirmConnection()
        airsim_connected = True
        print("[Vision Server] Connected to AirSim camera!")
    except Exception as e:
        airsim_connected = False
        client = None
        print(f"[Vision Server] AirSim connection failed/offline: {e}")

def generate_stub_hud():
    img = np.zeros((420, 680, 3), dtype=np.uint8)
    img[:] = (13, 15, 10)  # dark green-black

    h, w = 420, 680
    cx, cy = w//2, h//2

    GREEN_DIM = (30, 90, 30)
    GREEN_MED = (30, 130, 30)
    GREEN_BR  = (40, 180, 40)
    RED_DIM   = (30, 20, 180)
    AMBER     = (20, 100, 180)

    # Grid lines
    cv2.line(img, (0,0), (w,h), (15,25,15), 1)
    cv2.line(img, (w,0), (0,h), (15,25,15), 1)
    cv2.line(img, (cx,0), (cx,h), (15,25,15), 1)
    cv2.line(img, (0,cy), (w,cy), (15,25,15), 1)

    # Header bar
    cv2.rectangle(img, (0,0), (w,36), (13,26,13), -1)
    cv2.putText(img, "FALCON VISION  PORT 8002",
        (16,18), cv2.FONT_HERSHEY_PLAIN, 1.0,
        GREEN_MED, 1, cv2.LINE_AA)
    cv2.putText(img, "STUB MODE ACTIVE",
        (16,32), cv2.FONT_HERSHEY_PLAIN, 0.9,
        GREEN_DIM, 1, cv2.LINE_AA)

    # OFFLINE badge top right
    cv2.rectangle(img, (490,6), (636,30), (20,10,10), -1)
    cv2.rectangle(img, (490,6), (636,30),
        (80,30,30), 1)
    cv2.circle(img, (504,18), 4, (0,30,200), -1)
    cv2.putText(img, "AIRSIM OFFLINE",
        (514,22), cv2.FONT_HERSHEY_PLAIN, 0.9,
        (80,60,200), 1, cv2.LINE_AA)

    # Crosshair
    cv2.circle(img, (cx,cy), 60, GREEN_DIM, 1)
    cv2.circle(img, (cx,cy), 40, GREEN_DIM, 1)
    cv2.circle(img, (cx,cy), 8, GREEN_MED, 1)
    cv2.line(img, (cx-20,cy),(cx-12,cy), GREEN_BR, 1)
    cv2.line(img, (cx+12,cy),(cx+20,cy), GREEN_BR, 1)
    cv2.line(img, (cx,cy-20),(cx,cy-12), GREEN_BR, 1)
    cv2.line(img, (cx,cy+12),(cx,cy+20), GREEN_BR, 1)
    cv2.rectangle(img, (cx-50,cy-50),
        (cx+50,cy+50), GREEN_DIM, 1)

    # Camera unavailable banner
    cv2.rectangle(img, (cx-100,cy-25),
        (cx+100,cy+25), (20,10,10), -1)
    cv2.rectangle(img, (cx-100,cy-25),
        (cx+100,cy+25), (80,40,40), 1)
    cv2.putText(img, "CAMERA UNAVAILABLE",
        (cx-90,cy-8),
        cv2.FONT_HERSHEY_PLAIN, 1.0,
        (80,60,200), 1, cv2.LINE_AA)
    cv2.putText(img, "START AIRSIM TO ENABLE",
        (cx-85,cy+12),
        cv2.FONT_HERSHEY_PLAIN, 0.8,
        (60,40,160), 1, cv2.LINE_AA)

    # Left HUD
    left_labels = [
        "ALT   -- m",
        "SPD   -- m/s",
        "HDG   ---",
        "BAT   -- %",
        "GPS   NO FIX"
    ]
    for i, label in enumerate(left_labels):
        col = RED_DIM if i == 4 else GREEN_DIM
        cv2.putText(img, label, (40, 80+i*16),
            cv2.FONT_HERSHEY_PLAIN, 0.9,
            col, 1, cv2.LINE_AA)

    # Right HUD
    right_labels = [
        "YAW  ---",
        "PCH  ---",
        "ROL  ---",
        "VZ   -- m/s",
        "IMU  OFFLINE"
    ]
    for i, label in enumerate(right_labels):
        col = RED_DIM if i == 4 else GREEN_DIM
        cv2.putText(img, label, (520, 80+i*16),
            cv2.FONT_HERSHEY_PLAIN, 0.9,
            col, 1, cv2.LINE_AA)

    # Bottom left
    bot_labels = [
        "OBSTACLES: --",
        "SAFE ZONES: --",
        "YOLO   STANDBY",
        "SEG    STANDBY"
    ]
    for i, label in enumerate(bot_labels):
        cv2.putText(img, label, (40, 300+i*16),
            cv2.FONT_HERSHEY_PLAIN, 0.9,
            GREEN_DIM, 1, cv2.LINE_AA)

    # Footer
    cv2.rectangle(img, (0,384), (w,h),
        (13,26,13), -1)
    cv2.putText(img,
        "FALCON v1.0  VISION GUIDANCE  PORT 8002",
        (16,398),
        cv2.FONT_HERSHEY_PLAIN, 0.9,
        GREEN_DIM, 1, cv2.LINE_AA)

    # Encode to base64
    _, buf = cv2.imencode('.jpg', img,
        [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buf).decode('utf-8')

STUB_FRAME_B64 = generate_stub_hud()

def get_frame():
    global airsim_connected, client
    if not airsim_connected or client is None:
        if time.time() - LAST_CONNECTION_ATTEMPT > CONNECTION_COOLDOWN:
            connect_airsim()
        
    if airsim_connected and client is not None:
        try:
            import airsim
            responses = client.simGetImages([
                airsim.ImageRequest("front_center", airsim.ImageType.Scene, False, False)
            ])
            if responses and len(responses) > 0:
                resp = responses[0]
                img1d = np.frombuffer(resp.image_data_uint8, dtype=np.uint8)
                img_bgr = img1d.reshape(resp.height, resp.width, 3)
                img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
                return Image.fromarray(img_rgb)
        except Exception as e:
            print(f"[Vision Server] Error grabbing frame from AirSim: {e}")
            airsim_connected = False
            client = None
            
    return None

# Global cache for latest vision results
latest_vision_data = {
    "detections": [],
    "landing_zones": [],
    "image": STUB_FRAME_B64,  # base64 string
    "person_detected": False,
    "water_detected": False,
    "best_zone": None,
    "status": "ONLINE",
    "module_version": "1.0.0",
    "frame_ms": 0,
    "feed_type": "stub"
}

def vision_worker():
    global latest_vision_data, airsim_connected, client, yolo_model
    print("[Vision Server] Background worker thread started.")
    
    # Load YOLOv8 if possible
    try:
        from ultralytics import YOLO
        yolo_model = YOLO(os.path.join(_root_path, "yolov8n.pt"))
        print("[Vision Server] YOLOv8 Loaded.")
    except Exception as e:
        print(f"[Vision Server] Error loading YOLO: {e}")
    
    # Pre-load Segformer model
    try:
        load_model()
        print("[Vision Server] Segformer Loaded.")
    except Exception as e:
        print(f"[Vision Server] Error loading Segformer: {e}")
        
    # Initial attempt to connect to AirSim
    connect_airsim()
    
    while True:
        t0 = time.time()
        try:
            # 1. Grab frame
            pil_img = get_frame()
            
            if pil_img is None or not airsim_connected:
                # Bypass models, serve stub HUD directly
                latest_vision_data = {
                    "detections": [],
                    "landing_zones": [],
                    "image": STUB_FRAME_B64,
                    "person_detected": False,
                    "water_detected": False,
                    "best_zone": None,
                    "status": "ONLINE",
                    "module_version": "1.0.0",
                    "frame_ms": int((time.time() - t0) * 1000),
                    "feed_type": "stub"
                }
                time.sleep(0.5)
                continue
            
            # 2. Run Segformer Segmentation
            try:
                seg_map, type_map, overlay = segment_frame(pil_img)
                zones = find_safe_zones(type_map)
            except Exception as e:
                print(f"[Vision Server] Segmenter error: {e}")
                overlay = pil_img.resize((512, 512))
                zones = []
                
            # Convert overlay PIL image to numpy to draw YOLO detections
            overlay_np = np.array(overlay.convert("RGB"))
            H, W, _ = overlay_np.shape
            
            # 3. Run YOLOv8 Object Detection
            detections = []
            person_detected = False
            
            if yolo_model is not None:
                try:
                    img_resized = pil_img.resize((W, H))
                    img_resized_np = np.array(img_resized)
                    results = yolo_model(img_resized_np, conf=0.35, verbose=False)[0]
                    
                    for box in results.boxes:
                        cls_id = int(box.cls[0])
                        conf   = float(box.conf[0])
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        
                        if cls_id in HAZARD_CLASSES:
                            label, severity = HAZARD_CLASSES[cls_id]
                        else:
                            label, severity = results.names[cls_id], "safe"
                            
                        if label == "person":
                            person_detected = True
                            
                        detections.append({
                            "class": label,
                            "confidence": conf,
                            "bbox": [x1, y1, x2, y2]
                        })
                        
                        # Draw YOLO bounding box and label on semantic overlay
                        color = COLORS.get(severity, (60, 60, 60))
                        cv2.rectangle(overlay_np, (x1, y1), (x2, y2), color, 2)
                        tag = f"{label} {conf:.0%}"
                        cv2.putText(overlay_np, tag, (x1, y1 - 6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1, cv2.LINE_AA)
                except Exception as e:
                    print(f"[Vision Server] YOLO error: {e}")
                    
            # 4. Formulate response keys compatible with FALCON Integration Bridge
            best_zone = None
            if zones:
                best_zone = {
                    "x": zones[0]["x"],
                    "y": zones[0]["y"],
                    "w": zones[0]["w"],
                    "h": zones[0]["h"]
                }
                
            # Convert final overlay (blended Segformer + YOLO boxes) to Base64
            final_overlay_pil = Image.fromarray(overlay_np)
            import io
            buffered = io.BytesIO()
            final_overlay_pil.save(buffered, format="JPEG")
            image_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
            
            # Format according to Compatibility Check (Step 3)
            latest_vision_data = {
                "detections": detections,
                "landing_zones": [
                    {"x": z["x"], "y": z["y"], "w": z["w"], "h": z["h"], "score": z["score"]}
                    for z in zones
                ],
                "image": image_b64,
                "person_detected": person_detected,
                "water_detected": False,
                "best_zone": best_zone,
                "status": "ONLINE",
                "module_version": "1.0.0",
                "frame_ms": int((time.time() - t0) * 1000),
                "feed_type": "live"
            }
        except Exception as e:
            print(f"[Vision Server] Error in background worker loop: {e}")
            
        time.sleep(0.5)

@app.on_event("startup")
def startup_event():
    t = threading.Thread(target=vision_worker, daemon=True)
    t.start()

@app.get("/vision")
def get_vision_data():
    return latest_vision_data

if __name__ == "__main__":
    print("Starting FALCON Vision API Wrapper...")
    try:
        import config
        from urllib.parse import urlparse
        _vision_url = config.MODULE_APIS["vision"]["url"]
        _parsed = urlparse(_vision_url)
        _host = _parsed.hostname or "127.0.0.1"
        _port = _parsed.port or 8002
    except Exception:
        _host = "127.0.0.1"
        _port = 8002
    uvicorn.run(app, host=_host, port=_port, log_level="warning")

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
