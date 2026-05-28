"""
Drone Safe-Zone Vision System
AirSim live feed → YOLOv8 (obstacle/people detection) + BLIP (scene captioning)
Run: streamlit run drone_vision.py
Requires: pip install airsim ultralytics transformers torch streamlit opencv-python Pillow
"""

import os
import sys
import time

# Set HuggingFace cache to local project folder before importing transformers
_root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _root_path not in sys.path:
    sys.path.insert(0, _root_path)

_models_cache = os.path.join(_root_path, "models_cache")
os.environ["TRANSFORMERS_CACHE"] = _models_cache
os.environ["HF_HOME"] = _models_cache

import streamlit as st
import numpy as np
import cv2
from PIL import Image
import torch
import threading
from collections import deque
from transformers import BlipProcessor, BlipForConditionalGeneration

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Drone Safe-Zone Vision",
    page_icon="🛸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Styling ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Exo+2:wght@300;600;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Exo 2', sans-serif;
    background-color: #0a0e17;
    color: #c8d8e8;
}
.stApp { background-color: #0a0e17; }

h1, h2, h3 { font-family: 'Exo 2', sans-serif; font-weight: 800; color: #00e5ff; }
.metric-card {
    background: linear-gradient(135deg, #0d1526 0%, #111d30 100%);
    border: 1px solid #1e3a5f;
    border-left: 3px solid #00e5ff;
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 10px;
    font-family: 'Share Tech Mono', monospace;
}
.safe-badge {
    background: #0a2e1a; border: 1px solid #00ff88; color: #00ff88;
    border-radius: 4px; padding: 3px 10px; font-size: 0.75rem;
    display:inline-block; font-family: 'Share Tech Mono', monospace;
}
.warn-badge {
    background: #2e1a00; border: 1px solid #ffaa00; color: #ffaa00;
    border-radius: 4px; padding: 3px 10px; font-size: 0.75rem;
    display:inline-block; font-family: 'Share Tech Mono', monospace;
}
.danger-badge {
    background: #2e0a0a; border: 1px solid #ff3333; color: #ff3333;
    border-radius: 4px; padding: 3px 10px; font-size: 0.75rem;
    display:inline-block; font-family: 'Share Tech Mono', monospace;
}
.caption-box {
    background: #0d1526; border: 1px solid #1e3a5f;
    border-left: 3px solid #7b61ff;
    border-radius: 6px; padding: 10px 14px;
    font-family: 'Share Tech Mono', monospace; font-size: 0.85rem;
    color: #a0c0e0; margin-top: 8px;
}
.fps-display {
    font-family: 'Share Tech Mono', monospace;
    font-size: 0.7rem; color: #4a7a9b;
}
div[data-testid="stSidebar"] { background-color: #080c14; border-right: 1px solid #1e3a5f; }
</style>
""", unsafe_allow_html=True)

# ── Hazard classes (YOLOv8 COCO labels) ───────────────────────────────────────
HAZARD_CLASSES = {
    # People
    0: ("person", "danger"),
    # Animals
    15: ("bird", "warning"), 16: ("cat", "warning"), 17: ("dog", "warning"),
    18: ("horse", "danger"), 19: ("sheep", "warning"), 20: ("cow", "danger"),
    21: ("elephant", "danger"), 22: ("bear", "danger"), 23: ("zebra", "danger"),
    # Vehicles / obstacles
    1: ("bicycle", "warning"), 2: ("car", "danger"), 3: ("motorcycle", "warning"),
    5: ("bus", "danger"), 6: ("train", "danger"), 7: ("truck", "danger"),
    # Objects
    9: ("traffic light", "warning"), 11: ("stop sign", "warning"),
    # Outdoor / structures
    56: ("chair", "warning"), 57: ("couch", "warning"),
    60: ("dining table", "warning"), 63: ("laptop", "warning"),
}

COLORS = {
    "danger":  (0,  50, 255),   # red (BGR)
    "warning": (0, 160, 255),   # orange
    "safe":    (0, 220, 100),   # green
}

# ── Model loaders ─────────────────────────────────────────────────────────────

@st.cache_resource
def load_yolo():
    from ultralytics import YOLO
    model = YOLO("yolov8n.pt")   # nano — fastest for real-time
    return model

@st.cache_resource
def load_blip():
    processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
    model = BlipForConditionalGeneration.from_pretrained(
        "Salesforce/blip-image-captioning-base"
    )
    model.eval()
    return processor, model

# ── AirSim frame grab ─────────────────────────────────────────────────────────

def get_airsim_frame(client, camera_name="0"):
    """Pull one RGB frame from AirSim downward-facing camera."""
    import airsim
    responses = client.simGetImages([
        airsim.ImageRequest(camera_name, airsim.ImageType.Scene, False, False)
    ])
    resp = responses[0]
    img1d = np.frombuffer(resp.image_data_uint8, dtype=np.uint8)
    img_bgr = img1d.reshape(resp.height, resp.width, 3)
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

# ── Inference helpers ─────────────────────────────────────────────────────────

def run_yolo(model, frame_rgb, conf_thresh=0.35):
    """Returns annotated frame + detection summary dict."""
    results = model(frame_rgb, conf=conf_thresh, verbose=False)[0]
    annotated = frame_rgb.copy()
    detections = []

    for box in results.boxes:
        cls_id = int(box.cls[0])
        conf   = float(box.conf[0])
        x1, y1, x2, y2 = map(int, box.xyxy[0])

        if cls_id in HAZARD_CLASSES:
            label, severity = HAZARD_CLASSES[cls_id]
        else:
            label, severity = results.names[cls_id], "safe"

        color = COLORS[severity]
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        tag = f"{label} {conf:.0%}"
        cv2.putText(annotated, tag, (x1, y1 - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
        detections.append({"label": label, "severity": severity, "conf": conf})

    return annotated, detections

def run_blip(processor, model, frame_rgb):
    pil = Image.fromarray(frame_rgb)
    inputs = processor(pil, return_tensors="pt")
    with torch.no_grad():
        ids = model.generate(**inputs, max_new_tokens=50)
    return processor.decode(ids[0], skip_special_tokens=True)

def zone_status(detections):
    if any(d["severity"] == "danger"  for d in detections): return "UNSAFE",  "danger"
    if any(d["severity"] == "warning" for d in detections): return "CAUTION", "warn"
    return "SAFE", "safe"

# ── Sidebar ───────────────────────────────────────────────────────────────────

st.sidebar.markdown("## 🛸 Drone Vision Config")
try:
    import config
    _default_ip = getattr(config, "HOST", "127.0.0.1")
except Exception:
    _default_ip = "127.0.0.1"
airsim_ip   = st.sidebar.text_input("AirSim host IP", value=_default_ip)
camera_name = st.sidebar.selectbox("Camera", ["0","1","2","3","bottom_center"], index=0)
conf_thresh = st.sidebar.slider("YOLOv8 confidence threshold", 0.1, 0.9, 0.35, 0.05)
blip_every  = st.sidebar.slider("BLIP caption every N frames", 1, 30, 10)
show_raw    = st.sidebar.checkbox("Show raw (un-annotated) feed", value=False)

st.sidebar.markdown("---")
st.sidebar.markdown("### ⚠️ Hazard Legend")
st.sidebar.markdown("🔴 **Danger** — person, large animal, vehicle")
st.sidebar.markdown("🟠 **Warning** — small animal, obstacle")
st.sidebar.markdown("🟢 **Safe** — clear zone")

# ── Main UI ───────────────────────────────────────────────────────────────────

st.markdown("# 🛸 Drone Safe-Zone Vision")
st.markdown("**AirSim live feed · YOLOv8n obstacle detection · BLIP scene captioning**")

col_feed, col_panel = st.columns([3, 2])

with col_feed:
    feed_placeholder = st.empty()

with col_panel:
    st.markdown("### 📡 Status")
    status_placeholder  = st.empty()
    caption_placeholder = st.empty()
    detections_placeholder = st.empty()
    st.markdown("### 📊 Session Stats")
    stats_placeholder = st.empty()

# ── Connect + run ─────────────────────────────────────────────────────────────

start = st.button("▶ Connect & Start Feed", type="primary")
stop  = st.button("⏹ Stop")

if "running" not in st.session_state:
    st.session_state.running = False
if start:
    st.session_state.running = True
if stop:
    st.session_state.running = False

if st.session_state.running:
    # Load models
    with st.spinner("Loading YOLOv8…"):
        yolo_model = load_yolo()
    with st.spinner("Loading BLIP…"):
        proc_blip, model_blip = load_blip()

    # Connect AirSim
    try:
        import airsim
        client = airsim.MultirotorClient(ip=airsim_ip)
        client.confirmConnection()
        st.success(f"Connected to AirSim @ {airsim_ip}")
    except Exception as e:
        st.error(f"AirSim connection failed: {e}")
        st.info("💡 Make sure AirSim is running and `pip install airsim` is done.")
        st.session_state.running = False
        st.stop()

    frame_count  = 0
    last_caption = "Waiting for first caption…"
    last_fps     = 0.0
    danger_count = 0
    t_start      = time.time()

    while st.session_state.running:
        t0 = time.time()

        try:
            frame = get_airsim_frame(client, camera_name)
        except Exception as e:
            st.error(f"Frame grab error: {e}")
            break

        # YOLOv8
        annotated, detections = run_yolo(yolo_model, frame, conf_thresh)

        # BLIP every N frames
        if frame_count % blip_every == 0:
            last_caption = run_blip(proc_blip, model_blip, frame)

        # Status
        zone_label, zone_cls = zone_status(detections)
        if zone_cls == "danger": danger_count += 1

        # FPS
        elapsed = time.time() - t0
        last_fps = 1.0 / max(elapsed, 0.001)
        frame_count += 1

        # ── Render ──
        display = frame if show_raw else annotated
        feed_placeholder.image(display, channels="RGB", use_column_width=True)

        badge_html = {
            "safe":   '<span class="safe-badge">✅ SAFE ZONE</span>',
            "warn":   '<span class="warn-badge">⚠️ CAUTION</span>',
            "danger": '<span class="danger-badge">🚨 UNSAFE — HAZARD DETECTED</span>',
        }[zone_cls]

        status_placeholder.markdown(
            f"{badge_html}"
            f'<p class="fps-display">Frame #{frame_count} · {last_fps:.1f} FPS · '
            f'{time.time()-t_start:.0f}s elapsed</p>',
            unsafe_allow_html=True
        )

        caption_placeholder.markdown(
            f'<div class="caption-box">🧠 <b>BLIP:</b> {last_caption}</div>',
            unsafe_allow_html=True
        )

        # Detection list
        if detections:
            det_html = ""
            for d in detections[:8]:   # cap display at 8
                badge = {"danger":"danger-badge","warning":"warn-badge","safe":"safe-badge"}[d["severity"]]
                det_html += f'<span class="{badge}">{d["label"]} {d["conf"]:.0%}</span> '
            detections_placeholder.markdown(det_html, unsafe_allow_html=True)
        else:
            detections_placeholder.markdown(
                '<span class="safe-badge">No hazards detected</span>',
                unsafe_allow_html=True
            )

        stats_placeholder.markdown(
            f'<div class="metric-card">'
            f'Total frames: {frame_count}<br>'
            f'Hazard frames: {danger_count} ({100*danger_count/max(frame_count,1):.1f}%)<br>'
            f'Avg FPS: {frame_count/max(time.time()-t_start,1):.1f}'
            f'</div>',
            unsafe_allow_html=True
        )

        time.sleep(0.01)   # yield to Streamlit

else:
    feed_placeholder = col_feed.empty()
    col_feed.info("👆 Press **Connect & Start Feed** to begin live inference from AirSim.")
    col_panel.markdown("""
<div class="metric-card">
System ready.<br>
Models: YOLOv8n · BLIP-base<br>
Source: AirSim Python API<br>
</div>
""", unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.divider()
st.caption("Stack: AirSim `simGetImages` API · YOLOv8n (Ultralytics) · BLIP (Salesforce/HuggingFace) · Streamlit")