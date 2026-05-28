====================================================
  FALCON — Quick Start Guide
  Flight Analytics for Live Condition Optimization
====================================================

REQUIREMENTS:
  - Windows 10/11
  - Python 3.10 or higher
  - Internet connection (first run only)

HOW TO RUN:
  1. Double-click run_falcon.bat
  2. First run: auto-installs all dependencies
  3. Browser opens at http://localhost:8501
  4. Done!

OPTIONAL — AirSim simulation:
  1. Run Blocks.exe (keep open)
  2. In dashboard sidebar → "AirSim Live Link"

OPTIONAL — Teammate modules:
  Each teammate runs their own server:
  Sruthy  → python decision_engine.py   (port 8001)
  Abi     → Already started by bat file (port 8002)
  Sijadh  → python flight_controller.py (port 8003)
  Dashboard auto-detects when they come online.

TROUBLESHOOTING:
  Black dashboard screen → refresh browser (F5)
  Port already in use    → restart machine or
                           kill process using port
  Module shows OFFLINE   → their server not running
                           (stub data used, no crash)
  AirSim not connecting  → start Blocks.exe first

FILES:
  run_falcon.bat          → launcher (start here)
  setup_env.py            → auto-setup (runs once)
  health_monitor_api.py   → Arjun's health module
  master_dashboard.py     → main dashboard
  Visual AI/              → Abi's vision module
  config.py               → all settings
  FALCON_project_report.md → full documentation
  training/               → model retraining scripts

ADVANCED — Model Retraining:
  To retrain the LSTM model from scratch:
    cd training
    python generate_dataset.py
    python train_model.py
  This is only needed if lstm_health_model.pth
  is deleted or corrupted.

====================================================
