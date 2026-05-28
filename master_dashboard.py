# FALCON Master Dashboard
# Flight Analytics for Live Condition Optimization & Navigation

import os
import sys
import time
import json
import streamlit as st
import numpy as np
import base64
import matplotlib.pyplot as plt
import datetime
import copy
from PIL import Image
import logging

# Silence matplotlib font searching warnings
logging.getLogger('matplotlib').setLevel(logging.ERROR)

import config
from urllib.parse import urlparse
try:
    health_port = urlparse(config.MODULE_APIS["health"]["url"]).port or 8000
    decision_port = urlparse(config.MODULE_APIS["decision"]["url"]).port or 8001
    vision_port = urlparse(config.MODULE_APIS["vision"]["url"]).port or 8002
    flight_port = urlparse(config.MODULE_APIS["flight"]["url"]).port or 8003
except Exception:
    health_port = 8000
    decision_port = 8001
    vision_port = 8002
    flight_port = 8003

import module_schemas
from integration_bridge import IntegrationBridge, check_airsim_live
from fault_injector import FaultInjector
from crash_tester import CrashTester
import window_manager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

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


def render_all_charts(t_plot, hist_raw_baro, hist_fused_alt, hist_rpm0, hist_rpm1, hist_rpm2, hist_rpm3, hist_batt_v, forecast, hist_local_x, hist_local_y, motor_imbalance, gps_lost):
    plt.close('all')
    
    # Chart 1: Kalman Altitude Fusion
    fig1, ax1 = plt.subplots(figsize=(4, 3))
    fig1.patch.set_facecolor('#0B0F19')
    ax1.set_facecolor('#0B0F19')
    ax1.plot(t_plot, hist_raw_baro, label="Raw Baro", color="#94A3B8", alpha=0.4, linestyle=":")
    ax1.plot(t_plot, hist_fused_alt, label="Fused (Kalman)", color="#00F5FF", linewidth=2.0)
    ax1.set_title("Kalman Altitude Fusion", color="#E2E8F0", fontsize=9, fontweight="bold", family="Orbitron")
    ax1.tick_params(colors="#94A3B8", labelsize=7)
    ax1.grid(True, color="#1E293B", linestyle="--", alpha=0.3)
    ax1.legend(facecolor='#0B0F19', edgecolor='#1E293B', fontsize=6, labelcolor='#E2E8F0')
    for spine in ax1.spines.values():
        spine.set_color('#1E293B')

    # Chart 2: Motor Rotor RPMs
    fig2, ax2 = plt.subplots(figsize=(4, 3))
    fig2.patch.set_facecolor('#0B0F19')
    ax2.set_facecolor('#0B0F19')
    line0_w = 2.5 if motor_imbalance else 1.2
    color0 = "#EF4444" if motor_imbalance else "#00F5FF"
    ax2.plot(t_plot, hist_rpm0, label="Motor 0 (Cut)" if motor_imbalance else "Motor 0", color=color0, linewidth=line0_w)
    ax2.plot(t_plot, hist_rpm1, label="Motor 1", color="#10B981", linewidth=1.2)
    ax2.plot(t_plot, hist_rpm2, label="Motor 2", color="#F59E0B", linewidth=1.2)
    ax2.plot(t_plot, hist_rpm3, label="Motor 3", color="#9B5DE5", linewidth=1.2)
    ax2.set_title("Motor Rotor RPMs", color="#E2E8F0", fontsize=9, fontweight="bold", family="Orbitron")
    ax2.tick_params(colors="#94A3B8", labelsize=7)
    ax2.grid(True, color="#1E293B", linestyle="--", alpha=0.3)
    ax2.legend(facecolor='#0B0F19', edgecolor='#1E293B', fontsize=6, labelcolor='#E2E8F0')
    for spine in ax2.spines.values():
        spine.set_color('#1E293B')

    # Chart 3: Battery Voltage Forecast
    fig3, ax3 = plt.subplots(figsize=(4, 3))
    fig3.patch.set_facecolor('#0B0F19')
    ax3.set_facecolor('#0B0F19')
    past_len = min(30, len(hist_batt_v))
    x_past = np.arange(-past_len + 1, 1) * 0.1
    ax3.plot(x_past, hist_batt_v[-past_len:], color="#00F5FF", label="Battery V", linewidth=2.0)
    if len(forecast) > 0:
        try:
            import data_preprocessor
            prep = data_preprocessor.DataPreprocessor()
            batt_idx = prep.feature_names.index("battery_voltage")
            x_fore = np.arange(1, len(forecast) + 1) * 0.1
            ax3.plot(x_fore, forecast[:, batt_idx], color="#9B5DE5", linestyle="--", marker="o", markersize=2, label="LSTM Forecast")
        except Exception:
            pass
    ax3.axhline(13.5, color="#EF4444", linestyle="-.", label="Crit (13.5V)", linewidth=1.0)
    ax3.set_title("Battery Voltage Forecast", color="#E2E8F0", fontsize=9, fontweight="bold", family="Orbitron")
    ax3.tick_params(colors="#94A3B8", labelsize=7)
    ax3.set_ylim(10.5, 17.5)
    ax3.grid(True, color="#1E293B", linestyle="--", alpha=0.3)
    ax3.legend(facecolor='#0B0F19', edgecolor='#1E293B', fontsize=6, labelcolor='#E2E8F0')
    for spine in ax3.spines.values():
        spine.set_color('#1E293B')

    # Chart 4: GPS Local Trajectory
    fig4, ax4 = plt.subplots(figsize=(4, 3))
    fig4.patch.set_facecolor('#0B0F19')
    ax4.set_facecolor('#0B0F19')
    if gps_lost:
        ax4.text(0.5, 0.5, "GPS LOST\nNO FIX", color="#EF4444", fontsize=11, fontweight="bold", ha="center", va="center", family="Orbitron")
        ax4.set_xlim(-1, 1)
        ax4.set_ylim(-1, 1)
    else:
        ax4.plot(hist_local_x, hist_local_y, color="#10B981", alpha=0.6, linewidth=1.2, label="Path")
        if len(hist_local_x) > 0:
            ax4.scatter([hist_local_x[-1]], [hist_local_y[-1]], color="#EF4444", s=30, label="Drone")
        ax4.set_title("GPS Local Trajectory (m)", color="#E2E8F0", fontsize=9, fontweight="bold", family="Orbitron")
        ax4.legend(facecolor='#0B0F19', edgecolor='#1E293B', fontsize=6, labelcolor='#E2E8F0')
    ax4.tick_params(colors="#94A3B8", labelsize=7)
    ax4.grid(True, color="#1E293B", linestyle="--", alpha=0.3)
    for spine in ax4.spines.values():
        spine.set_color('#1E293B')

    return fig1, fig2, fig3, fig4


# Set page config
st.set_page_config(
    page_title="FALCON — Live Flight Condition Optimization",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium styling using CSS injection
st.markdown("""
    <style>
        /* Import premium typography */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Orbitron:wght@500;700;900&family=Outfit:wght@300;400;600;800&display=swap');
        
        /* General background and fonts */
        .main {
            background-color: #060913;
            color: #E2E8F0;
            font-family: 'Outfit', 'Inter', sans-serif;
        }
        
        div[data-testid="stSidebar"] {
            background-color: #0B0F19;
            border-right: 1px solid #1E293B;
        }
        
        /* Prevent dimming/blur during Streamlit rerun */
        div[data-testid="stAppViewContainer"] {
            opacity: 1 !important;
            filter: none !important;
        }
        [data-stale="true"] {
            opacity: 1 !important;
            filter: none !important;
        }
        [data-stale="true"] * {
            opacity: 1 !important;
            filter: none !important;
        }
        
        /* Hide the running status widget in top right to look cleaner */
        div[data-testid="stStatusWidget"] {
            visibility: hidden;
            height: 0px;
            position: absolute;
        }
        
        /* Glassmorphism Metric Cards */
        .metric-card {
            background: linear-gradient(135deg, rgba(22, 34, 56, 0.6) 0%, rgba(15, 23, 42, 0.8) 100%);
            border: 1px solid rgba(42, 62, 92, 0.7);
            border-radius: 16px;
            padding: 24px;
            text-align: center;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.4);
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        .metric-card:hover {
            border-color: #00F5FF;
            box-shadow: 0 8px 32px 0 rgba(0, 245, 255, 0.25);
            transform: translateY(-3px);
        }
        
        .metric-title {
            font-size: 13px;
            color: #94A3B8;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            margin-bottom: 12px;
        }
        
        .metric-value {
            font-size: 34px;
            font-weight: 800;
            font-family: 'Orbitron', sans-serif;
            text-shadow: 0 0 10px rgba(0, 245, 255, 0.2);
        }
        
        /* Module Panels */
        .module-panel {
            background-color: rgba(11, 15, 25, 0.8);
            border: 1px solid rgba(30, 41, 59, 0.8);
            border-radius: 12px;
            padding: 16px;
            height: 100%;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
            transition: all 0.3s ease;
        }
        .module-panel:hover {
            border-color: rgba(0, 245, 255, 0.4);
        }
        .module-title {
            font-family: 'Orbitron', sans-serif;
            font-size: 15px;
            font-weight: 700;
            border-bottom: 2px solid #1E293B;
            padding-bottom: 8px;
            margin-bottom: 12px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .module-footer {
            margin-top: 14px;
            font-size: 10px;
            color: #64748B;
            border-top: 1px solid rgba(30, 41, 59, 0.5);
            padding-top: 6px;
        }
        
        /* Status Badges */
        .status-badge {
            font-size: 11px;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 6px;
            text-transform: uppercase;
        }
        .status-online {
            background-color: rgba(16, 185, 129, 0.15);
            color: #10B981;
            border: 1px solid #10B981;
        }
        .status-degraded {
            background-color: rgba(245, 158, 11, 0.15);
            color: #F59E0B;
            border: 1px solid #F59E0B;
        }
        .status-offline {
            background-color: rgba(239, 68, 68, 0.15);
            color: #EF4444;
            border: 1px solid #EF4444;
        }
        .status-version {
            background-color: rgba(59, 130, 246, 0.15);
            color: #3B82F6;
            border: 1px solid #3B82F6;
            animation: version-glow 1.5s infinite alternate;
        }
        
        @keyframes version-glow {
            0% { box-shadow: 0 0 5px rgba(59, 130, 246, 0.2); }
            100% { box-shadow: 0 0 15px rgba(59, 130, 246, 0.6); }
        }
        
        /* Emergency Banner Pulsing */
        .pulse-banner-emergency {
            background-color: rgba(239, 68, 68, 0.15);
            border: 2px solid #EF4444;
            border-radius: 12px;
            padding: 16px;
            text-align: center;
            margin-bottom: 24px;
            box-shadow: 0 0 20px rgba(239, 68, 68, 0.3);
            animation: pulse-border 1.5s infinite;
        }
        
        @keyframes pulse-border {
            0% { border-color: #EF4444; box-shadow: 0 0 10px rgba(239, 68, 68, 0.2); }
            50% { border-color: #F87171; box-shadow: 0 0 25px rgba(239, 68, 68, 0.5); }
            100% { border-color: #EF4444; box-shadow: 0 0 10px rgba(239, 68, 68, 0.2); }
        }
        
        /* Warning Banner */
        .pulse-banner-warning {
            background-color: rgba(245, 158, 11, 0.12);
            border: 1px solid #F59E0B;
            border-radius: 12px;
            padding: 16px;
            text-align: center;
            margin-bottom: 24px;
        }
    </style>
""", unsafe_allow_html=True)

# Initialize primitive session state variables first (so Logger doesn't throw errors)
if "system_log" not in st.session_state:
    st.session_state.system_log = []
if "log_paused" not in st.session_state:
    st.session_state.log_paused = False
if "prev_health_score" not in st.session_state:
    st.session_state.prev_health_score = 100.0
if "prev_alert_state" not in st.session_state:
    st.session_state.prev_alert_state = "NORMAL"
if "prev_position" not in st.session_state:
    st.session_state.prev_position = {"x": 0.0, "y": 0.0, "z": 0.0}
if "prev_module_statuses" not in st.session_state:
    st.session_state.prev_module_statuses = {"health": "OFFLINE", "decision": "OFFLINE", "vision": "OFFLINE", "flight": "OFFLINE"}
if "prev_anomalies" not in st.session_state:
    st.session_state.prev_anomalies = {}
if "api_logged_error" not in st.session_state:
    st.session_state.api_logged_error = False

# Docking states
if "dock_active" not in st.session_state:
    st.session_state.dock_active = False
if "original_style" not in st.session_state:
    st.session_state.original_style = None
if "hwnd_blocks" not in st.session_state:
    st.session_state.hwnd_blocks = None
if "hwnd_browser" not in st.session_state:
    st.session_state.hwnd_browser = None

# Sidebar controls
if "dock_x" not in st.session_state:
    st.session_state.dock_x = 340
if "dock_y" not in st.session_state:
    st.session_state.dock_y = 150
if "dock_w" not in st.session_state:
    st.session_state.dock_w = 800
if "dock_h" not in st.session_state:
    st.session_state.dock_h = 600

# Initialize Session State Components
if "bridge" not in st.session_state:
    st.session_state.bridge = IntegrationBridge()
    st.session_state.bridge.start()
    st.session_state.injector = FaultInjector()
    
    # Historic buffers for chart plots
    st.session_state.hist_time = []
    st.session_state.hist_health = []
    st.session_state.hist_batt_v = []
    st.session_state.hist_fused_alt = []
    st.session_state.hist_raw_baro = []
    st.session_state.hist_rpm0 = []
    st.session_state.hist_rpm1 = []
    st.session_state.hist_rpm2 = []
    st.session_state.hist_rpm3 = []
    st.session_state.hist_local_x = []
    st.session_state.hist_local_y = []
    st.session_state.test_results = None
    
    # Pre-populate log with startup message
    timestamp_init = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
    st.session_state.system_log.append({
        "timestamp": timestamp_init,
        "level": "INFO",
        "message": "FALCON Master Dashboard initialized."
    })
    st.session_state.system_log.append({
        "timestamp": timestamp_init,
        "level": "INFO",
        "message": "Integration Bridge started in Live AirSim Mode."
    })

bridge = st.session_state.bridge
injector = st.session_state.injector
airsim_live = bridge.get_airsim_connected()


# Circular buffer logger helper class
class SystemLogger:
    @staticmethod
    def log(message, level="INFO"):
        if st.session_state.log_paused:
            return
        
        timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        log_entry = {
            "timestamp": timestamp,
            "level": level,
            "message": message
        }
        st.session_state.system_log.append(log_entry)
        if len(st.session_state.system_log) > 50:
            st.session_state.system_log.pop(0)

    @staticmethod
    def clear():
        st.session_state.system_log = []

    @staticmethod
    def export():
        try:
            log_path = os.path.join(BASE_DIR, "FALCON_session_log.txt")
            with open(log_path, "w", encoding="utf-8") as f:
                for entry in st.session_state.system_log:
                    f.write(f"[{entry['timestamp']}] [{entry['level']}] {entry['message']}\n")
            return f"Log successfully exported to {log_path}"
        except Exception as e:
            return f"Export failed: {e}"


def run_state_change_logging(health_score, alert_state, statuses, pos, anomalies):
    # 1. Health Score Change
    prev_h = st.session_state.prev_health_score
    if abs(health_score - prev_h) >= 5.0:
        diff = health_score - prev_h
        arrow = "↑" if diff > 0 else "↓"
        SystemLogger.log(f"[SCORE CHANGE] {prev_h:.1f}% → {health_score:.1f}% ({arrow}{abs(diff):.1f}%)", level="WARN" if diff < 0 else "INFO")
        st.session_state.prev_health_score = health_score

    # 2. Alert State Change
    prev_alert = st.session_state.prev_alert_state
    if alert_state != prev_alert:
        SystemLogger.log(f"[STATE CHANGE] {prev_alert} → {alert_state}", level="EMERGENCY" if alert_state == "EMERGENCY_LANDING" else "INFO")
        st.session_state.prev_alert_state = alert_state

    # 3. Teammate Module Status Changes
    for mod_name, current_status in statuses.items():
        prev_status = st.session_state.prev_module_statuses.get(mod_name, "OFFLINE")
        if current_status != prev_status:
            level = "INFO"
            if current_status == "OFFLINE":
                level = "WARN"
            SystemLogger.log(f"{mod_name.upper()} module status: {current_status}", level=level)
            st.session_state.prev_module_statuses[mod_name] = current_status

    # 4. Drone Position Change
    prev_pos = st.session_state.prev_position
    dx = pos.get("x", 0.0) - prev_pos.get("x", 0.0)
    dy = pos.get("y", 0.0) - prev_pos.get("y", 0.0)
    dz = pos.get("z", 0.0) - prev_pos.get("z", 0.0)
    dist = np.sqrt(dx*dx + dy*dy + dz*dz)
    if dist >= 0.5:
        SystemLogger.log(f"Drone moved to x:{pos.get('x',0.0):.2f} y:{pos.get('y',0.0):.2f} z:{pos.get('z',0.0):.2f}", level="AIRSIM")
        st.session_state.prev_position = copy.deepcopy(pos)

    # 5. Anomaly flags turning True
    for anom_name, flag_val in anomalies.items():
        prev_flag = st.session_state.prev_anomalies.get(anom_name, False)
        if flag_val and not prev_flag:
            SystemLogger.log(f"[ANOMALY DETECTED] {anom_name.replace('_', ' ').upper()} is active", level="WARN")
        st.session_state.prev_anomalies[anom_name] = flag_val


def render_system_log():
    log_entries = st.session_state.system_log
    log_html = ""
    for entry in reversed(log_entries):
        lvl = entry["level"]
        color = "#E2E8F0"  # Default light grey
        if lvl == "INFO":
            color = "#10B981"  # green
        elif lvl == "WARN":
            color = "#F59E0B"  # yellow
        elif lvl == "ALERT":
            color = "#F97316"  # orange
        elif lvl == "EMERGENCY" or lvl == "STATE CHANGE":
            color = "#EF4444"  # red
        elif lvl == "FAULT INJECTED":
            color = "#EC4899"  # pink/magenta
        elif lvl == "AIRSIM":
            color = "#60A5FA"  # light blue
        elif lvl == "API ERROR":
            color = "#F87171"  # light red
            
        log_html += f'<div style="font-family: monospace; font-size: 12px; margin-bottom: 4px; color: {color};">' \
                    f'<span style="color:#64748B;">[{entry["timestamp"]}]</span> ' \
                    f'<strong>[{lvl}]</strong> {entry["message"]}</div>'
                    
    if not log_html:
        log_html = '<div style="color: #64748B; font-family: monospace; font-size:12px;">No log entries yet.</div>'
        
    st.markdown(f"""
        <div style="background-color: #0B0F19; border: 1px solid #1E293B; border-radius: 8px; padding: 12px; height: 200px; overflow-y: auto; box-shadow: inset 0 2px 8px rgba(0,0,0,0.8);">
            {log_html}
        </div>
    """, unsafe_allow_html=True)


# --- SIDEBAR PANEL ---
st.sidebar.markdown(
    "<h2 style='color:#00F5FF; font-family:Orbitron; text-align:center; font-weight:900; letter-spacing:1px;'>FALCON FLIGHT PANEL</h2>",
    unsafe_allow_html=True
)
st.sidebar.markdown("<p style='text-align:center; color:#94A3B8; font-size:12px; margin-top:-10px;'>Live Analytics & Condition Optimization</p>", unsafe_allow_html=True)
st.sidebar.write("---")

# 1. Simulator Mode Status
st.sidebar.markdown(
    "<p style='font-family:Orbitron; color:#94A3B8; font-size:11px; margin-bottom:6px; letter-spacing:1px; font-weight:600;'>AIRSIM CONNECTION STATUS</p>", 
    unsafe_allow_html=True
)
if airsim_live:
    st.sidebar.markdown(
        "<div style='background-color: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.4); border-radius: 8px; padding: 10px 14px; display: flex; align-items: center; gap: 10px; margin-bottom: 20px;'>"
        "<span style='color: #10B981; animation: pulse 1.5s infinite;'>🟢</span>"
        "<span style='color: #E2E8F0; font-family: Outfit; font-size: 13px; font-weight: 600;'>AirSim CONNECTED</span>"
        "</div>", 
        unsafe_allow_html=True
    )
else:
    st.sidebar.markdown(
        "<div style='background-color: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.4); border-radius: 8px; padding: 10px 14px; display: flex; align-items: center; gap: 10px; margin-bottom: 20px;'>"
        "<span style='color: #EF4444; animation: pulse 1.5s infinite;'>🔴</span>"
        "<span style='color: #E2E8F0; font-family: Outfit; font-size: 13px; font-weight: 600;'>AirSim NOT CONNECTED</span>"
        "</div>", 
        unsafe_allow_html=True
    )

st.sidebar.markdown("### CAMERA VIEW")

_temp_full_state = bridge.get_full_state()
flight_data = _temp_full_state.get("flight", {})
bird_active = flight_data.get("bird_view", False)

cam_label = "Switch to FPV" if bird_active else "Switch to Bird View"
if st.sidebar.button(cam_label, use_container_width=True):
    try:
        import requests as req
        req.post("http://localhost:8003/camera/toggle", timeout=1.0)
        SystemLogger.log(
            f"Camera switched to {'FPV' if bird_active else 'BIRD VIEW'}",
            level="INFO"
        )
        st.rerun()
    except Exception as e:
        st.sidebar.error(f"Camera switch failed: {e}")

if st.sidebar.button("Reset to FPV", use_container_width=True):
    try:
        import requests as req
        req.post("http://localhost:8003/camera/reset", timeout=1.0)
        SystemLogger.log("Camera hard reset to FPV", level="INFO")
        st.rerun()
    except Exception as e:
        st.sidebar.error(f"Camera reset failed: {e}")

# Show current camera state
if bird_active:
    st.sidebar.info("Bird's Eye View Active")
else:
    st.sidebar.caption("FPV Mode Active")

st.sidebar.write("---")

# 2. Xbox Controller Toggle
xbox_active_cb = st.sidebar.checkbox("Virtual Xbox Controller Mode", value=bridge.xbox_active)
if xbox_active_cb != bridge.xbox_active:
    bridge.set_xbox_active(xbox_active_cb)
    SystemLogger.log(f"Virtual Xbox Controller Mode set to {xbox_active_cb}", level="INFO")

st.sidebar.write("---")

# 3. Interactive Controls (Docking)
st.sidebar.markdown("<h4 style='font-family:Orbitron; color:#00F5FF; font-size:14px; letter-spacing:1px;'>AIRSIM DOCKING CONTROL</h4>", unsafe_allow_html=True)
dock_active_val = st.sidebar.checkbox("Dock AirSim Window", value=st.session_state.dock_active)
if dock_active_val != st.session_state.dock_active:
    st.session_state.dock_active = dock_active_val
    SystemLogger.log(f"AirSim Window Docking set to {dock_active_val}", level="INFO")
    
if st.session_state.dock_active:
    dock_x_val = st.sidebar.slider("Dock X Offset (px)", 0, 1920, st.session_state.dock_x)
    if dock_x_val != st.session_state.dock_x:
        st.session_state.dock_x = dock_x_val
        SystemLogger.log(f"Dock X Offset set to {dock_x_val}px", level="INFO")
        
    dock_y_val = st.sidebar.slider("Dock Y Offset (px)", 0, 1080, st.session_state.dock_y)
    if dock_y_val != st.session_state.dock_y:
        st.session_state.dock_y = dock_y_val
        SystemLogger.log(f"Dock Y Offset set to {dock_y_val}px", level="INFO")
        
    dock_w_val = st.sidebar.slider("Dock Width (px)", 100, 1920, st.session_state.dock_w)
    if dock_w_val != st.session_state.dock_w:
        st.session_state.dock_w = dock_w_val
        SystemLogger.log(f"Dock Width set to {dock_w_val}px", level="INFO")
        
    dock_h_val = st.sidebar.slider("Dock Height (px)", 100, 1080, st.session_state.dock_h)
    if dock_h_val != st.session_state.dock_h:
        st.session_state.dock_h = dock_h_val
        SystemLogger.log(f"Dock Height set to {dock_h_val}px", level="INFO")

st.sidebar.write("---")

try:
    from env_validator import EnvironmentValidator
    from config import AIRSIM_ENVIRONMENTS
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### ENVIRONMENT")
    
    env_names = list(AIRSIM_ENVIRONMENTS.keys())
    default_env = st.session_state.get("active_env") or getattr(config, "ACTIVE_ENVIRONMENT", "AirSimNH")
    if default_env not in env_names:
        default_env = "AirSimNH"
    selected_env = st.sidebar.selectbox(
        "Active Environment",
        env_names,
        index=env_names.index(default_env)
    )
    st.session_state.active_env = selected_env
    env_info = AIRSIM_ENVIRONMENTS[selected_env]
    st.sidebar.caption(env_info["description"])
    st.sidebar.caption(
        f"Size: {env_info['size_mb']}MB | "
        f"CV Quality: {env_info['cv_quality']}")
    st.sidebar.caption(
        f"Best for: {env_info['recommended_for']}")
    
    if st.sidebar.button("Validate Environment"):
        with st.sidebar:
            with st.spinner("Checking AirSim..."):
                v = EnvironmentValidator()
                report = v.full_report()
            if report.get("connected"):
                st.success(
                    f"Connected: "
                    f"{report.get('detected_environment')}")
                for sensor, status in \
                        report.get("sensors", {}).items():
                    if status == "OK":
                        st.success(f"{sensor}: OK")
                    else:
                        st.error(f"{sensor}: FAIL")
            else:
                st.error("AirSim not running")
                st.info("Start environment .exe first")
            for w in report.get("warnings", []):
                st.warning(w)
    
    if not env_info.get("has_obstacles"):
        st.sidebar.info(
            "Tip: Use AirSimNH for better CV testing")
    if env_info.get("has_water"):
        st.sidebar.info(
            "Water environment - water detection active")

except Exception as e:
    st.sidebar.warning(f"Env selector error: {e}")

# 4. Fault Injector Buttons
st.sidebar.markdown("<h4 style='font-family:Orbitron; color:#E2E8F0; font-size:14px; letter-spacing:1px;'>FAULT INJECTOR</h4>", unsafe_allow_html=True)
st.sidebar.write("Simulate sensor and hardware degradation:")

if st.sidebar.button("Inject Battery Cell Failure", use_container_width=True):
    injector.inject_fault("battery_collapse")
    SystemLogger.log("[FAULT INJECTED] Battery Cell Failure", level="FAULT INJECTED")
if st.sidebar.button("Inject Rotor 0 Degradation", use_container_width=True):
    injector.inject_fault("motor_degradation")
    SystemLogger.log("[FAULT INJECTED] Rotor 0 Degradation", level="FAULT INJECTED")
if st.sidebar.button("Inject GPS Signal Loss", use_container_width=True):
    injector.inject_fault("gps_loss")
    SystemLogger.log("[FAULT INJECTED] GPS Signal Loss", level="FAULT INJECTED")
if st.sidebar.button("Inject GPS Spoofing Drift", use_container_width=True):
    injector.inject_fault("gps_spoofing")
    SystemLogger.log("[FAULT INJECTED] GPS Spoofing Drift", level="FAULT INJECTED")
if st.sidebar.button("Inject High Structural Vibration", use_container_width=True):
    injector.inject_fault("unstable_vibration")
    SystemLogger.log("[FAULT INJECTED] High Structural Vibration", level="FAULT INJECTED")

if st.sidebar.button("CLEAR ALL INJECTED FAULTS", type="primary", use_container_width=True):
    injector.clear_all_faults()
    SystemLogger.log("All faults cleared.", level="INFO")

st.sidebar.write("---")

# 5. Automated Crash Test Panel
st.sidebar.markdown("<h4 style='font-family:Orbitron; color:#E2E8F0; font-size:14px; letter-spacing:1px;'>AUTOMATED CRASH TESTS</h4>", unsafe_allow_html=True)
scenarios = [
    "All 5 Scenarios",
    "test_motor_cutoff",
    "test_battery_collapse",
    "test_gps_spoof",
    "test_combined_fault",
    "test_xbox_handoff"
]
selected_scenario = st.sidebar.selectbox("Test Method", scenarios)
if st.sidebar.button("Execute Crash Test Suite", use_container_width=True):
    st.sidebar.info("Initializing fault tester...")
    tester = CrashTester()
    
    try:
        if selected_scenario == "All 5 Scenarios":
            results = tester.run_all()
            st.session_state.test_results = results
        else:
            tester.monitor.start()
            test_func = getattr(tester, selected_scenario)
            res = test_func()
            tester.monitor.stop()
            st.session_state.test_results = [res]
        st.sidebar.success("Test execution complete!")
        SystemLogger.log(f"Executed crash test scenario: {selected_scenario}", level="INFO")
    except Exception as e:
        st.sidebar.error(f"Execution failed: {e}")
        SystemLogger.log(f"Crash test scenario execution failed: {e}", level="WARN")
    finally:
        pass

st.sidebar.write("---")

# 6. Core Emergency Buttons
col_force, col_reset = st.sidebar.columns(2)
with col_force:
    if st.button("FORCE LAND", type="primary", use_container_width=True):
        injector.inject_fault("battery_collapse")
        SystemLogger.log("[FAULT INJECTED] FORCE LAND (Battery Collapse)", level="FAULT INJECTED")
with col_reset:
    if st.button("HARD RESET", use_container_width=True):
        injector.clear_all_faults()
        st.session_state.hist_time.clear()
        st.session_state.hist_health.clear()
        st.session_state.hist_batt_v.clear()
        st.session_state.hist_fused_alt.clear()
        st.session_state.hist_raw_baro.clear()
        st.session_state.hist_rpm0.clear()
        st.session_state.hist_rpm1.clear()
        st.session_state.hist_rpm2.clear()
        st.session_state.hist_rpm3.clear()
        st.session_state.hist_local_x.clear()
        st.session_state.hist_local_y.clear()
        st.session_state.test_results = None
        
        # Undock window if parented
        if st.session_state.original_style is not None and st.session_state.hwnd_blocks:
            try:
                window_manager.undock_blocks_window(st.session_state.hwnd_blocks, st.session_state.original_style)
            except Exception:
                pass
            st.session_state.original_style = None
            st.session_state.hwnd_blocks = None
            st.session_state.hwnd_browser = None
            st.session_state.dock_active = False
            
        SystemLogger.log("Hard reset completed. History buffers cleared.", level="INFO")

# Helper function to get badge html
def get_badge_html(status):
    if status == "ONLINE":
        return '<span class="status-badge status-online">ONLINE</span>'
    elif status == "DEGRADED":
        return '<span class="status-badge status-degraded">DEGRADED</span>'
    elif status == "VERSION_CHANGED":
        return '<span class="status-badge status-version">VER CHANGED</span>'
    else:
        return '<span class="status-badge status-offline">OFFLINE</span>'


# 1. Retrieve full system state from the Integration Bridge (background threads)
full_state = bridge.get_full_state()
statuses = bridge.get_module_status()

# Handle version changed toasts
for name in ["health", "decision", "vision", "flight"]:
    if bridge.state[name]["toast_pending"]:
        st.toast(f"{name.upper()} MODULE VERSION UPDATED to {bridge.state[name]['version']}!")
        bridge.reset_toast(name)

health_data = full_state.get("health", {})
decision_data = full_state.get("decision", {})
vision_data = full_state.get("vision", {})
flight_data = full_state.get("flight", {})

# Safely extract metrics
health_score = health_data.get("health_score", 100.0)
failure_probability = health_data.get("failure_probability", 0.0)
controllability = health_data.get("remaining_controllability", 100.0)
alert_state = health_data.get("alert_state", "NORMAL")
alert_display = {"NORMAL": "NORMAL", "WARNING": "WARNING", "EMERGENCY_LANDING": "EMERGENCY"}.get(alert_state, alert_state)
fail_type = health_data.get("failure_type", "Healthy")

telemetry = health_data.get("telemetry", {})
raw_telemetry = health_data.get("raw_telemetry", {})
forecast = np.array(health_data.get("forecast", []))

# Append history buffers (keep last 60 ticks)
if airsim_live:
    curr_t = time.time()
    st.session_state.hist_time.append(curr_t)
    st.session_state.hist_health.append(health_score)
    st.session_state.hist_batt_v.append(telemetry.get("battery_voltage", 16.8))
    st.session_state.hist_fused_alt.append(telemetry.get("fused_alt", 0.0))
    st.session_state.hist_raw_baro.append(raw_telemetry.get("baro_alt", 0.0))
    st.session_state.hist_rpm0.append(telemetry.get("motor_rpm_0", 0.0))
    st.session_state.hist_rpm1.append(telemetry.get("motor_rpm_1", 0.0))
    st.session_state.hist_rpm2.append(telemetry.get("motor_rpm_2", 0.0))
    st.session_state.hist_rpm3.append(telemetry.get("motor_rpm_3", 0.0))
    st.session_state.hist_local_x.append(telemetry.get("local_x", 0.0))
    st.session_state.hist_local_y.append(telemetry.get("local_y", 0.0))
    
    if len(st.session_state.hist_time) > 60:
        st.session_state.hist_time.pop(0)
        st.session_state.hist_health.pop(0)
        st.session_state.hist_batt_v.pop(0)
        st.session_state.hist_fused_alt.pop(0)
        st.session_state.hist_raw_baro.pop(0)
        st.session_state.hist_rpm0.pop(0)
        st.session_state.hist_rpm1.pop(0)
        st.session_state.hist_rpm2.pop(0)
        st.session_state.hist_rpm3.pop(0)
        st.session_state.hist_local_x.pop(0)
        st.session_state.hist_local_y.pop(0)

if len(st.session_state.hist_time) > 0:
    t_plot = [t - st.session_state.hist_time[0] for t in st.session_state.hist_time]
else:
    t_plot = []

# Trigger the state-change logging comparison
run_state_change_logging(
    health_score=health_score,
    alert_state=alert_state,
    statuses=statuses,
    pos=flight_data.get("position", {"x": 0.0, "y": 0.0, "z": 0.0}),
    anomalies=health_data.get("anomalies", {})
)

# 7. Telemetry Heartbeat (every 5 seconds)
if "last_heartbeat" not in st.session_state:
    st.session_state.last_heartbeat = 0.0

if time.time() - st.session_state.last_heartbeat >= 5.0:
    st.session_state.last_heartbeat = time.time()
    SystemLogger.log(
        f"Heartbeat — Alt: {telemetry.get('fused_alt', 0.0):.2f}m | "
        f"Battery: {telemetry.get('battery_voltage', 0.0):.2f}V | "
        f"Health Score: {health_score:.1f}% | "
        f"Alert: {alert_state}",
        level="INFO"
    )

# --- HEADER TITLE ---
st.markdown("<h1 style='text-align:center; color:#E2E8F0; font-family:Orbitron; letter-spacing:3px; font-weight:900; margin-top:-10px;'>PROJECT FALCON</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center; color:#00F5FF; font-size:14px; margin-top:-15px; letter-spacing:2px; font-weight:600;'>FLIGHT ANALYTICS FOR LIVE CONDITION OPTIMIZATION & NAVIGATION</p>", unsafe_allow_html=True)

# API Status Banner (uses local background bridge state status to prevent main thread blocking and screen dimming)
health_status = statuses.get("health", "OFFLINE")
if health_status in ["ONLINE", "VERSION_CHANGED"]:
    st.success(f"API Connected — Health: {health_score:.1f}%  Alert: {alert_state}")
else:
    st.error(f"Cannot reach Health API (Bridge Status: {health_status})")
    if not st.session_state.api_logged_error:
        SystemLogger.log(f"Cannot reach Health API (Bridge Status: {health_status})", level="API ERROR")
        st.session_state.api_logged_error = True

if health_status in ["ONLINE", "VERSION_CHANGED"]:
    st.session_state.api_logged_error = False

# Render layout elements directly in the main area (no st.empty container)

# --- ROW 1: System Alert Banner ---
try:
    if alert_state == "EMERGENCY_LANDING":
        st.markdown(f"""
            <div class="pulse-banner-emergency">
                <h3 style='color: #FF5555; margin: 0; font-family: Orbitron; font-size: 20px; font-weight:900;'>
                    CRITICAL FAULT ACTIVATED: {fail_type.upper()} — AUTO-LAND IN PROGRESS
                </h3>
                <p style='color: #FCA5A5; margin: 6px 0 0 0; font-size:14px;'>
                    Emergency landing protocol initiated. Fused health index degraded to {health_score:.1f}%. Drone holding position for controlled descent.
                </p>
            </div>
        """, unsafe_allow_html=True)
    elif alert_state == "WARNING":
        st.markdown(f"""
            <div class="pulse-banner-warning">
                <h4 style='color: #F59E0B; margin: 0; font-family: Orbitron; font-weight:700;'>
                    PREDICTIVE SAFETY WARNING: {fail_type.upper()}
                </h4>
                <p style='color: #FDE047; margin: 6px 0 0 0; font-size:13px;'>
                    Predictive algorithms indicate safety boundary breach. Blended risk factors high.
                </p>
            </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
            <div style='background-color: rgba(16, 185, 129, 0.08); border: 1px solid rgba(16, 185, 129, 0.6); border-radius: 12px; padding: 14px; text-align: center; margin-bottom: 24px;'>
                <span style='color: #10B981; font-weight: 700;'>SYSTEM NOMINAL</span> — Autonomous autopilot running. Sensor Kalman filter and PyTorch LSTM predictions within nominal thresholds.
            </div>
        """, unsafe_allow_html=True)
except Exception as e:
    st.error(f"Error rendering alert banner: {e}")

# --- ROW 2: Key Metric Cards ---
try:
    c1, c2, c3, c4 = st.columns(4)
    h_color = "#10B981" if health_score >= 75 else ("#F59E0B" if health_score >= 45 else "#EF4444")
    p_color = "#EF4444" if failure_probability >= 0.7 else ("#F59E0B" if failure_probability >= 0.3 else "#10B981")
    c_color = "#10B981" if controllability >= 75 else ("#F59E0B" if controllability >= 45 else "#EF4444")
    
    with c1:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">Health Score</div>
                <div class="metric-value" style="color: {h_color};">{health_score:.1f}%</div>
            </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">Failure Prob</div>
                <div class="metric-value" style="color: {p_color};">{failure_probability * 100:.1f}%</div>
            </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">Controllability</div>
                <div class="metric-value" style="color: {c_color};">{controllability:.1f}%</div>
            </div>
        """, unsafe_allow_html=True)
    with c4:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">Autopilot Alert</div>
                <div class="metric-value" style="color: {h_color}; font-size:18px; padding-top:10px; word-break:break-all; line-height:1.2;">{alert_display}</div>
            </div>
        """, unsafe_allow_html=True)
except Exception as e:
    st.error(f"Error rendering metric cards: {e}")

st.write("")

# --- ROW 3: Live Charts (4 Columns) ---
try:
    if not airsim_live:
        st.warning("AirSim offline: Telemetry streams and prediction charts are frozen.")
    else:
        import hashlib, json

        chart_data_sig = hashlib.md5(json.dumps({
            "alt": st.session_state.hist_fused_alt[-5:] if st.session_state.hist_fused_alt else [],
            "rpm": st.session_state.hist_rpm0[-5:] if st.session_state.hist_rpm0 else [],
            "batt": st.session_state.hist_batt_v[-5:] if st.session_state.hist_batt_v else [],
            "x": st.session_state.hist_local_x[-5:] if st.session_state.hist_local_x else [],
        }, default=str).encode()).hexdigest()

        if st.session_state.get("last_chart_sig") != chart_data_sig or "cached_figs" not in st.session_state:
            st.session_state.last_chart_sig = chart_data_sig
            motor_imbalance = health_data.get("anomalies", {}).get("motor_imbalance", False)
            gps_lost = health_data.get("anomalies", {}).get("gps_loss", False)
            st.session_state.cached_figs = render_all_charts(
                t_plot=t_plot,
                hist_raw_baro=st.session_state.hist_raw_baro,
                hist_fused_alt=st.session_state.hist_fused_alt,
                hist_rpm0=st.session_state.hist_rpm0,
                hist_rpm1=st.session_state.hist_rpm1,
                hist_rpm2=st.session_state.hist_rpm2,
                hist_rpm3=st.session_state.hist_rpm3,
                hist_batt_v=st.session_state.hist_batt_v,
                forecast=forecast,
                hist_local_x=st.session_state.hist_local_x,
                hist_local_y=st.session_state.hist_local_y,
                motor_imbalance=motor_imbalance,
                gps_lost=gps_lost
            )

        fig1, fig2, fig3, fig4 = st.session_state.cached_figs

        chart_col1, chart_col2, chart_col3, chart_col4 = st.columns(4)
        with chart_col1:
            st.pyplot(fig1)
        with chart_col2:
            st.pyplot(fig2)
        with chart_col3:
            st.pyplot(fig3)
        with chart_col4:
            st.pyplot(fig4)
except Exception as e:
    st.error(f"Error rendering live charts: {e}")

st.write("")

# --- ROW 4: Integration Panels (4 Columns) ---
try:
    col_arjun, col_sruthy, col_abi, col_sijadh = st.columns(4)
    
    # Panel 1: Arjun (Health Monitor)
    with col_arjun:
        anoms = health_data.get("anomalies", {})
        active_anom_list = [k for k, v in anoms.items() if v]
        anom_html = ""
        if active_anom_list:
            for a in active_anom_list:
                anom_html += f"<li style='color:#EF4444; font-weight:600;'>{a.replace('_', ' ').title()}</li>"
        else:
            anom_html = "<li style='color:#10B981;'>None (System Nominal)</li>"
            
        active_faults = health_data.get("active_faults", {})
        active_faults_str = ", ".join([k for k, v in active_faults.items() if v]) or "None"
        
        panel_html = f"""
            <div class="module-panel">
                <div class="module-title">
                    <span>HEALTH MONITOR</span>
                    {get_badge_html(statuses.get("health", "OFFLINE"))}
                </div>
                <p style="font-size:11px; color:#94A3B8; margin-top:-8px;">Owner: Arjun (FastAPI :{health_port})</p>
                <div style="font-size:12px; margin-top:10px;">
                    <strong>Active Anomalies:</strong>
                    <ul style="margin-top:4px; padding-left:16px;">
                        {anom_html}
                    </ul>
                    <div style="margin-top:10px;">
                        <strong>Active Faults:</strong> {active_faults_str}
                    </div>
                </div>
                <div class="module-footer">
                    Version: {health_data.get("module_version", "unknown")}
                </div>
            </div>
        """
        st.markdown(panel_html, unsafe_allow_html=True)
            
    # Panel 2: Sruthy (Decision Engine)
    with col_sruthy:
        action_str = decision_data.get("action", "STANDBY")
        act_color = "#10B981" if action_str in ["STANDBY", "HOVER"] else "#EF4444"
        
        st.markdown(f"""
            <div class="module-panel">
                <div class="module-title">
                    <span>DECISION ENGINE</span>
                    {get_badge_html(statuses.get("decision", "OFFLINE"))}
                </div>
                <p style="font-size:11px; color:#94A3B8; margin-top:-8px;">Owner: Sruthy (Port {decision_port})</p>
                <div style="font-size:12px; margin-top:10px;">
                    <div><strong>Current Action:</strong> <span style="color:{act_color}; font-weight:700;">{action_str}</span></div>
                    <div style="margin-top:6px;"><strong>Landing Zone:</strong> {decision_data.get("landing_zone") or "None"}</div>
                    <div style="margin-top:6px;"><strong>Zone Type:</strong> {decision_data.get("zone_type", "unknown")}</div>
                    <div style="margin-top:6px;"><strong>Confidence:</strong> {decision_data.get("confidence", 0.0) * 100:.1f}%</div>
                    <div style="margin-top:6px;"><strong>Reason:</strong> {decision_data.get("reason", "")}</div>
                </div>
                <div class="module-footer">
                    Version: {decision_data.get("module_version", "unknown")}
                </div>
            </div>
        """, unsafe_allow_html=True)
            
    # Panel 3: Abi (Vision Guidance)
    with col_abi:
        frame_b64 = vision_data.get("frame_b64")
        img_html = ""
        if frame_b64:
            img_html = f'<img src="data:image/png;base64,{frame_b64}" style="width: 100%; border-radius: 8px; margin-top: 8px; border: 1px solid #1E293B;" />'
        else:
            img_html = '<div style="background-color:#1E293B; color:#94A3B8; text-align:center; padding:20px; border-radius:8px; margin-top:8px; font-size:11px;">Vision feed offline</div>'
        
        obstacles = vision_data.get("obstacles", [])
        safe_z = vision_data.get("safe_zones", [])
        
        vision_status = statuses.get("vision", "OFFLINE")
        if vision_data.get("feed_type") == "stub":
            vision_status = "OFFLINE"
            
        panel_html = f"""
            <div class="module-panel">
                <div class="module-title">
                    <span>VISION GUIDANCE</span>
                    {get_badge_html(vision_status)}
                </div>
                <p style="font-size:11px; color:#94A3B8; margin-top:-8px;">Owner: Abi (Port {vision_port})</p>
                <div style="font-size:12px; margin-top:8px;">
                    {img_html}
                    <div style="margin-top:8px;">
                        <strong>Obstacles Detected:</strong> {len(obstacles)}<br/>
                        <strong>Safe Landing Zones:</strong> {len(safe_z)}
                    </div>
                </div>
                <div class="module-footer">
                    Version: {vision_data.get("module_version", "unknown")}
                </div>
            </div>
        """
        st.markdown(panel_html, unsafe_allow_html=True)
            
    # Panel 4: Sijadh (Flight Control)
    with col_sijadh:
        pos = flight_data.get("position", {"x": 0.0, "y": 0.0, "z": 0.0})
        vel_data = flight_data.get("velocity", {"vx": 0.0, "vy": 0.0, "vz": 0.0})
        target = flight_data.get("target") or {"x": "-", "y": "-", "z": "-"}
        prog = flight_data.get("progress", 0.0)
        prog_percent = min(100.0, max(0.0, prog))
        
        xbox_active = flight_data.get("xbox_active", False)
        xbox_badge = (
            '<span style="background:rgba(251,146,60,0.15); color:#FB923C; border:1px solid #FB923C; '
            'border-radius:4px; padding:1px 7px; font-size:10px; font-weight:700;">XBOX ACTIVE</span>'
            if xbox_active else
            '<span style="background:rgba(100,116,139,0.15); color:#64748B; border:1px solid #475569; '
            'border-radius:4px; padding:1px 7px; font-size:10px; font-weight:700;">MANUAL OFF</span>'
        )
        
        mode_str = flight_data.get("mode", "STANDBY")
        mode_colors = {
            "MANUAL":  "#3B82F6",   # blue
            "GUIDED":  "#10B981",   # green
            "TAKEOFF": "#EAB308",   # yellow
            "LAND":    "#F97316",   # orange
            "LANDED":  "#64748B",   # grey
        }
        mode_color = mode_colors.get(mode_str, "#00F5FF")
        
        panel_html = f"""
            <div class="module-panel">
                <div class="module-title">
                    <span>FLIGHT CONTROL</span>
                    {get_badge_html(statuses.get("flight", "OFFLINE"))}
                </div>
                <p style="font-size:11px; color:#94A3B8; margin-top:-8px;">Owner: Sijadh (Port {flight_port})</p>
                <div style="font-size:12px; margin-top:10px;">
                    <div><strong>Flight Mode:</strong> <span style="font-weight:700; color:{mode_color};">{mode_str}</span></div>
                    <div style="margin-top:6px;"><strong>Position:</strong> ({pos.get("x",0.0):.1f}, {pos.get("y",0.0):.1f}, {pos.get("z",0.0):.1f})</div>
                    <div style="margin-top:4px;"><strong>Target:</strong> ({target.get("x")}, {target.get("y")}, {target.get("z")})</div>
                    <div style="margin-top:4px;"><strong>Velocity:</strong> ({vel_data.get("vx",0.0):.1f}, {vel_data.get("vy",0.0):.1f}, {vel_data.get("vz",0.0):.1f})</div>
                    <div style="margin-top:6px;"><strong>Override:</strong> {xbox_badge}</div>
                    <div style="margin-top:6px;"><strong>Auto Landing Progress:</strong> {prog_percent:.1f}%</div>
                    <div style="background-color: #1E293B; border-radius: 4px; height: 8px; width: 100%; margin-top: 6px; overflow: hidden;">
                        <div style="background-color: #00F5FF; width: {prog_percent}%; height: 100%;"></div>
                    </div>
                </div>
                <div class="module-footer">
                    Version: {flight_data.get("module_version", "unknown")}
                </div>
            </div>
        """
        st.markdown(panel_html, unsafe_allow_html=True)
except Exception as e:
    st.error(f"Error rendering integration panels: {e}")

# --- ROW 5: Automated Crash Test Results (Conditional) ---
try:
    if st.session_state.test_results:
        st.write("---")
        st.markdown("<h3 style='font-family:Orbitron; color:#E2E8F0; font-size:16px; letter-spacing:1.5px; font-weight:700;'>AUTOMATED FAULT INJECTION TEST REPORT</h3>", unsafe_allow_html=True)
        for res in st.session_state.test_results:
            passed_str = "PASS" if res["passed"] else "FAIL"
            st.write(f"**Scenario:** `{res['scenario']}` | **Status:** {passed_str} | **Latency:** `{res['latency_s']}s` | **Peak Health Drop:** `{res['peak_health_drop']}%` | **Alert Triggered:** `{res['alert_triggered']}`")
            st.info(f"**Notes:** {res['notes']}")
            st.write("")
except Exception as e:
    st.error(f"Error rendering crash test report: {e}")

# --- ROW 6: Live monospace activity log panel ---
try:
    st.write("---")
    st.markdown("<h3 style='font-family:Orbitron; color:#E2E8F0; font-size:16px; letter-spacing:1.5px; font-weight:700;'>LIVE SYSTEM LOG</h3>", unsafe_allow_html=True)
    
    # Log Action Buttons
    col_log1, col_log2, col_log3 = st.columns(3)
    with col_log1:
        if st.button("Clear Log", use_container_width=True):
            SystemLogger.clear()
            st.toast("System log cleared!")
    with col_log2:
        if st.button("Export Log", use_container_width=True):
            msg = SystemLogger.export()
            st.success(msg)
            st.toast("System log exported!")
    with col_log3:
        btn_text = "Resume Log" if st.session_state.log_paused else "Pause Log"
        if st.button(btn_text, use_container_width=True):
            st.session_state.log_paused = not st.session_state.log_paused
            st.toast(f"Log {'paused' if st.session_state.log_paused else 'resumed'}!")
            
    # Monospace log box
    render_system_log()
except Exception as e:
    st.error(f"Error rendering live system log: {e}")


# --- Window Docking Execution Loop ---
if st.session_state.dock_active:
    try:
        # Search for browser window
        if not st.session_state.hwnd_browser:
            browsers = window_manager.find_windows_by_title("FALCON")
            if browsers:
                for hwnd, title in browsers:
                    if "FALCON" in title:
                        st.session_state.hwnd_browser = hwnd
                        break
        
        # Search for Blocks window
        if not st.session_state.hwnd_blocks:
            blocks = window_manager.find_windows_by_title("Blocks Environment")
            if not blocks:
                blocks = window_manager.find_windows_by_title("Blocks")
            if blocks:
                hwnd_blocks = None
                for hwnd, title in blocks:
                    if "Environment" in title:
                        hwnd_blocks = hwnd
                        break
                if not hwnd_blocks:
                    hwnd_blocks = blocks[0][0]
                st.session_state.hwnd_blocks = hwnd_blocks
                
        if st.session_state.hwnd_browser and st.session_state.hwnd_blocks:
            orig_style = window_manager.dock_blocks_window(
                st.session_state.hwnd_blocks,
                st.session_state.hwnd_browser,
                st.session_state.dock_x,
                st.session_state.dock_y,
                st.session_state.dock_w,
                st.session_state.dock_h
            )
            if orig_style is not None and st.session_state.original_style is None:
                st.session_state.original_style = orig_style
    except Exception as e:
        st.sidebar.error(f"Docking error: {e}")
else:
    # Undock if active previously
    if st.session_state.original_style is not None and st.session_state.hwnd_blocks:
        try:
            window_manager.undock_blocks_window(st.session_state.hwnd_blocks, st.session_state.original_style)
        except Exception:
            pass
        st.session_state.original_style = None
        st.session_state.hwnd_blocks = None
        st.session_state.hwnd_browser = None


if "logged_start" not in st.session_state:
    st.session_state.logged_start = True
    log_change(
        filename="master_dashboard.py",
        change_title="Master dashboard UI initialized",
        what_changed="Rendered combined metrics, status badges, and chart visualizations",
        why="Display overall Capstone drone flight status to flight operators"
    )

# Continuous refresh loop check
time.sleep(0.1)
st.rerun()
