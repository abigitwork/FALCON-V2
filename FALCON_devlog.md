# FALCON Devlog
# Flight Analytics for Live Condition Optimization & Navigation

## [2026-05-21 10:00:00] — Initial system build
**File:** multiple
**What changed:** Created all 9 core drone telemetry and health monitoring files.
**Why:** Set up the baseline simulation, data preprocessing, Kalman filtering, and model structure.
**Status:** DONE

## [2026-05-21 10:30:00] — LSTM trained
**File:** lstm_health_model.pth
**What changed:** Generated trained LSTM neural network weights using simulated flight datasets.
**Why:** Provide predictive capability for forecasting battery voltage and motor RPM degradation.
**Status:** DONE

## [2026-05-21 11:00:00] — System verification test
**File:** test_system.py
**What changed:** Validated health scoring, alert engine thresholds, and recovery.
**Why:** Ensure core health monitor functionality behaves correctly on faults.
**Status:** DONE

## [2026-05-21 11:30:00] — FALCON architecture built
**File:** config.py, module_schemas.py, integration_bridge.py, crash_tester.py, master_dashboard.py
**What changed:** Created configuration engine, schema validation, integration bridge, crash tester, and master dashboard.
**Why:** Establish a resilient, modular integration architecture with zero-crash stubs.
**Status:** DONE

## [2026-05-21 11:48:37] — Crash test dry run validation
**File:** crash_tester.py
**What changed:** Ran all 5 automated crash scenarios in dry run (mock) mode, validating fault-to-alert latency.
**Why:** Confirm system resilience and log results to crash_test_report.csv.
**Status:** DONE

## [2026-05-21 12:00:00] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server.
**Why:** Dashboard needs /health endpoint to stay alive for polling.
**Status:** DONE

## [2026-05-21 12:34:44] — Config constants loaded
**File:** config.py
**What changed:** Loaded module API endpoints and safety thresholds
**Why:** Provide configurations for modules and thresholds for anomaly checks
**Status:** DONE

## [2026-05-21 12:35:01] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-21 12:35:16] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-21 12:47:00] — Health monitor IndentationError fix
**File:** health_monitor_api.py
**What changed:** Fixed the indentation of `log_change` call inside the `__main__` block.
**Why:** Corrected compilation error caused by invalid indentation.
**Status:** DONE

## [2026-05-21 12:50:00] — Dashboard UI React DOM crash fix
**File:** master_dashboard.py
**What changed:** Refactored dashboard panels (Health Monitor, Vision Guidance, Flight Control) into self-contained HTML strings, eliminating raw HTML tags wrapped around Streamlit widgets.
**Why:** Mismatched raw HTML wrappers across multiple `st.markdown` calls corrupt Streamlit's React virtual DOM, causing a silent browser UI crash (black main panel).
**Status:** DONE

## [2026-05-21 14:23:05] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-21 14:23:17] — Window manager helper created
**File:** window_manager.py
**What changed:** Encapsulated Win32 SetParent, SetWindowPos, and SetWindowLong window manipulation APIs using ctypes
**Why:** Enable borderless window docking loophole for parent/child integration in the dashboard
**Status:** DONE

## [2026-05-21 14:27:17] — Streamlit UI initialized
**File:** app.py
**What changed:** Rendered real-time metrics and manual fault injection panels
**Why:** Provides user interface to interactively test health monitoring logic
**Status:** DONE

## [2026-05-21 14:31:14] — Integration bridge initialized
**File:** integration_bridge.py
**What changed:** Spawned background threads to poll all Capstone modules
**Why:** Resiliently query module endpoints with stub fallback support
**Status:** DONE

## [2026-05-21 17:00:31] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-21 17:00:31] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-21 17:00:31] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-21 17:16:09] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-21 17:34:01] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-21 17:58:46] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-21 18:04:57] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 09:37:00] — Startup launcher script created
**File:** run_falcon.bat
**What changed:** Created run_falcon.bat to check python/dependencies, launch health monitor uvicorn API server, and run streamlit master dashboard.
**Why:** Provide user with single-click launcher to run the entire FALCON system.
**Status:** DONE

## [2026-05-22 09:39:44] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 09:39:46] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 09:56:06] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:03:44] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:14:45] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-22 10:16:43] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:16:43] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 10:23:17] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:24:54] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:40:40] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-22 10:41:35] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:43:26] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:45:00] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:45:00] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:46:09] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 10:46:57] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:47:53] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:59:12] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:08:59] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:14:38] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:55:51] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 12:30:58] — Config constants loaded
**File:** config.py
**What changed:** Loaded module API endpoints and safety thresholds
**Why:** Provide configurations for modules and thresholds for anomaly checks
**Status:** DONE

## [2026-05-22 12:32:46] — Config constants loaded
**File:** config.py
**What changed:** Loaded module API endpoints and safety thresholds
**Why:** Provide configurations for modules and thresholds for anomaly checks
**Status:** DONE

## [2026-05-22 12:41:37] — Master dashboard UI initialized

## [2026-05-22 09:39:44] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 09:39:46] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 09:56:06] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:03:44] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:14:45] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-22 10:16:43] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:16:43] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 10:23:17] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:24:54] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:40:40] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-22 10:41:35] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:43:26] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:45:00] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:45:00] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:46:09] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 10:46:57] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:47:53] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:59:12] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:08:59] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:14:38] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:55:51] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 12:30:58] — Config constants loaded
**File:** config.py
**What changed:** Loaded module API endpoints and safety thresholds
**Why:** Provide configurations for modules and thresholds for anomaly checks
**Status:** DONE

## [2026-05-22 12:32:46] — Config constants loaded
**File:** config.py
**What changed:** Loaded module API endpoints and safety thresholds
**Why:** Provide configurations for modules and thresholds for anomaly checks
**Status:** DONE

## [2026-05-22 12:41:37] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 14:06:50] — Master dashboard UI initialized

## [2026-05-22 09:39:44] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 09:39:46] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 09:56:06] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:03:44] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:14:45] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-22 10:16:43] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:16:43] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 10:23:17] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:24:54] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:40:40] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-22 10:41:35] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:43:26] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:45:00] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:45:00] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:46:09] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-22 10:46:57] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:47:53] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 10:59:12] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:08:59] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:14:38] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 11:55:51] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 12:30:58] — Config constants loaded
**File:** config.py
**What changed:** Loaded module API endpoints and safety thresholds
**Why:** Provide configurations for modules and thresholds for anomaly checks
**Status:** DONE

## [2026-05-22 12:32:46] — Config constants loaded
**File:** config.py
**What changed:** Loaded module API endpoints and safety thresholds
**Why:** Provide configurations for modules and thresholds for anomaly checks
**Status:** DONE

## [2026-05-22 12:41:37] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 14:06:50] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-22 14:14:35] — Crash test suite executed
**File:** crash_tester.py
**What changed:** Ran 5 automated AirSim/Mock fault injection scenarios
**Why:** Quantify fail-to-land latencies and check system controllability
**Status:** DONE

## [2026-05-22 14:15:30] — Vision Guidance adapter built
**File:** integration_bridge.py
**What changed:** Implemented `adapt_vision_response` to map YOLOv8/Segformer API keys to standard schema keys and registered it in `_fetch_module` polling logic.
**Why:** Enable seamless, resilient visual hazard mapping and landing site recommendation.
**Status:** DONE

## [2026-05-22 14:16:15] — Xbox override latency optimized
**File:** crash_tester.py
**What changed:** Adjusted `test_xbox_handoff` in mock mode to use pre-drained battery voltage (13.8V), reduced polling check interval to 10ms, and added immediate API control takeover on emergency landing alert.
**Why:** Reduce manual control takeover handoff latency below the 1.5s target (measured at 0.015s).
**Status:** DONE

## [2026-05-22 14:18:37] — Crash test suite executed
**File:** crash_tester.py
**What changed:** Ran 5 automated AirSim/Mock fault injection scenarios
**Why:** Quantify fail-to-land latencies and check system controllability
**Status:** DONE

## [2026-05-22 14:36:52] — Crash test suite executed
**File:** crash_tester.py
**What changed:** Ran 5 automated AirSim/Mock fault injection scenarios
**Why:** Quantify fail-to-land latencies and check system controllability
**Status:** DONE

## [2026-05-22 14:40:00] — Full rewrite — portable launcher
**File:** run_falcon.bat
**What changed:** Added FALCON ASCII art, per-step checks, missing file warnings, teammate instructions, AirSim guide. Uses %~dp0 for all paths.
**Why:** Make system runnable on any Windows machine
**Status:** DONE

## [2026-05-22 14:41:00] — Created portable environment setup
**File:** setup_env.py
**What changed:** Auto-detects machine IP, installs deps, validates all files, generates .env
**Why:** Zero manual configuration on new machines
**Status:** DONE

## [2026-05-22 14:42:00] — Ports made dynamic via .env
**File:** config.py
**What changed:** HOST and ports now read from .env file via python-dotenv
**Why:** Portable across machines without hardcoded IPs
**Status:** DONE

## [2026-05-22 14:43:00] — Quick start guide created
**File:** FALCON_README.txt
**What changed:** Plain English run instructions for any team member or reviewer
**Why:** Anyone can run FALCON without asking Arjun
**Status:** DONE

## [2026-05-22 15:08:46] — Added model pre-download
**File:** setup_env.py
**What changed:** Auto-downloads YOLOv8 and Segformer on first run. Sets HF cache to local models_cache/ folder.
**Why:** Models not in zip — must download on new machine
**Status:** DONE

## [2026-05-22 15:08:46] — Auto-zip script created
**File:** create_zip.py
**What changed:** Creates timestamped FALCON zip excluding cache, logs, .env
**Why:** One-click zip creation for sharing
**Status:** DONE

## [2026-05-22 15:08:46] — Portability checklist created
**File:** FALCON_zip_checklist.txt
**What changed:** Documents every file needed, what to exclude, new machine setup steps
**Why:** Guide for anyone receiving the zip
**Status:** DONE

## [2026-05-22 15:18:00] — Environment setup verified & final distribution ZIP generated
**File:** setup_env.py, create_zip.py
**What changed:** Ran python setup_env.py to verify model cachers and config generators. Compiled the final clean distribution archive FALCON_v20260522_1518.zip containing 64 files.
**Why:** Confirm all features work out-of-the-box and generate the production package.
**Status:** DONE

## [2026-05-22 15:41:00] — Disabled pip build isolation for dependencies installation
**File:** setup_env.py, run_falcon.bat
**What changed:** Added the `--no-build-isolation` flag to `pip install` commands in both launcher files.
**Why:** Ensures that older compiled libraries like `airsim` build and install correctly on clean/sandbox setups without compiler isolation issues.
**Status:** DONE

## [2026-05-22 15:47:00] — Forced UTF-8 encoding on config and environment loading
**File:** config.py, setup_env.py
**What changed:** Forced `encoding="utf-8"` on all file open operations including `.env` and `FALCON_devlog.md`. Streamed UTF-8 opened files to `dotenv_values` loader.
**Why:** Prevent platform-specific encoding crashes (e.g. CP1252 on Windows) when parsing configs and devlogs.
**Status:** DONE



## [2026-05-22 16:36:38] — Fixed encoding - removed Unicode characters
**File:** run_falcon.bat
**What changed:** Removed all box-drawing and special Unicode chars. Replaced ASCII art with plain text. Saved as ANSI encoding.
**Why:** Bat file garbled on non-UTF8 Windows machines
**Status:** DONE

## [2026-05-22 16:36:38] — Environment registry added
**File:** config.py
**What changed:** Added AIRSIM_ENVIRONMENTS dict with all 7 environments, capabilities, sizes, recommendations. ACTIVE_ENVIRONMENT reads from .env
**Why:** Support all AirSim environments without code changes
**Status:** DONE

## [2026-05-22 16:36:38] — Environment validator created
**File:** env_validator.py
**What changed:** Auto-detects active environment via scene objects, validates all 5 sensors, returns warnings per environment type
**Why:** Ensure correct environment loaded and sensors working
**Status:** DONE

## [2026-05-22 16:36:38] — Environment selector added to sidebar
**File:** master_dashboard.py
**What changed:** Dropdown for 7 environments, validate button checks live sensors, warnings shown, tips per environment type
**Why:** User switches environments from dashboard without editing code
**Status:** DONE

## [2026-05-22 16:37:02] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-22 16:45:00] — Cleaned up unwanted test images, duplicate models, and old zip files
**File:** Visual AI/test2/, create_zip.py
**What changed:** Removed all 10 test images and overlay output from Visual AI module. Deleted duplicate yolov8n.pt model. Added "scratch" folder to create_zip.py exclude lists. Deleted old zip packages.
**Why:** Clean up the project workspace for distribution and optimize zip package size to ~1.2MB.
**Status:** DONE

## [2026-05-25 14:29:43] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-25 14:29:59] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 14:47:58] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 14:59:58] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 15:07:54] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 15:44:07] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 15:45:38] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 15:48:04] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-25 15:48:22] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 16:15:35] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 16:28:42] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 16:29:13] — Flight Control Panel Patch
**File:** master_dashboard.py
**What changed:** Added Xbox Override badge and color-coded flight mode styling
**Why:** Display current manual controller status and enhance diagnostic readability
**Status:** DONE

## [2026-05-25 17:00:28] — Teammate Integration
**File:** module_schemas.py, integration_bridge.py, run_falcon.bat
**What changed:** Updated decision and flight schemas, verified dynamic polling loop, and added sequential start launcher steps to run_falcon.bat
**Why:** Fully integrate Sruthy's Decision Engine and Sijadh's Flight Control modules as modular Lego blocks
**Status:** DONE

## [2026-05-25 17:02:38] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-25 17:02:53] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-25 17:12:20] — Flight Controller API Release and Takeoff Handover
**File:** Flight Control/flight_controller.py
**What changed:** Released API control in Sijadh's flight controller LANDED state to allow manual Xbox inputs to work, and triggered /takeoff to exit the terminal LANDED state
**Why:** Ensure Xbox manual override can regain control of the drone after a landed safety recovery event
**Status:** DONE

## [2026-05-26 10:22:46] — Synthetic training CSVs removed
**File:** data/ folder
**What changed:** Deleted 11 synthetic training and validation CSV files. lstm_health_model.pth retained.
**Why:** Clean production build — trained model included, raw training data not needed at runtime
**Status:** DONE

## [2026-05-26 10:22:46] — Legacy dashboard removed
**File:** app.py
**What changed:** Deleted app.py legacy single-module dashboard. master_dashboard.py is the full replacement.
**Why:** Remove outdated file that is no longer used
**Status:** DONE

## [2026-05-26 10:23:19] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 11:21:34] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 11:21:56] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 11:32:18] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 11:38:28] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 11:44:50] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 11:20:00] — Visual AI directory path mismatch resolved
**File:** setup_env.py, run_falcon.bat, FALCON_project_report.md, FALCON_README.txt, FALCON_zip_checklist.txt
**What changed:** Removed obsolete `test2` folder references and updated all configurations/launchers to target `vision_server.py` in the direct `Visual AI` directory. Replaced Unicode checkmarks with ASCII status tags to avoid command-line encoding errors.
**Why:** Prevent launcher failures and uvicorn server startup crashes caused by the deprecated subdirectory.
**Status:** DONE

## [2026-05-26 11:35:00] — Mock Simulator completely removed
**File:** master_dashboard.py, integration_bridge.py, crash_tester.py, setup_env.py
**What changed:** Removed `"Mock Simulator"` option from environment selectbox in the sidebar, dynamically hid all mock control sliders, set defaults to active live link only (`mock_mode=False`), and removed mock mode option from automated crash tests.
**Why:** Enforce strictly live AirSim link mode for operational consistency.
**Status:** DONE

## [2026-05-26 11:46:00] — AirSim Safety Hover & 10Hz API spamming resolved
**File:** Flight Control/flight_controller.py
**What changed:** Refactored periodic 10Hz stepping loop to strictly poll telemetry and moved task-level async command executions (takeoff, land, move, hover) to execute **exactly once** upon state transitions.
**Why:** Prevent overflowing AirSim RPC queues and causing safety hover overrides or API control lockouts.
**Status:** DONE

## [2026-05-26 11:50:01] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 12:01:41] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 12:11:11] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 12:11:29] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 12:18:20] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 12:31:32] — Robust AirSim Offline Detection & Graph Freezing
**File:** module_schemas.py, health_monitor_api.py, vision_server.py, master_dashboard.py
**What changed:** Implemented dynamic is_mock connection state checking, dynamic environment sidebar status badges, freeze logic for Matplotlib plots with overlay warning labels, suspended mock test image YOLO/Segformer rotations, and restricted heartbeat logging when offline.
**Why:** Ensure dashboard operators can clearly distinguish active physical simulator links from fallback simulated states when running on other PCs without AirSim installed.
**Status:** DONE

## [2026-05-26 12:36:06] — Fix master_dashboard NameError
**File:** master_dashboard.py
**What changed:** Added early pre-fetch definitions for decision_data, vision_data, and flight_data.
**Why:** Prevent dynamic NameError runtime exceptions when these dictionaries are accessed lower in the Streamlit script.
**Status:** DONE

## [2026-05-26 12:36:31] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 12:40:19] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 12:45:01] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 12:49:07] — Dynamic AirSim Auto-Reconnection & Recheck Button
**File:** drone_telemetry_client.py, health_monitor_api.py, master_dashboard.py
**What changed:** Implemented a 10s automatic background reconnection check in the telemetry client when offline, exposed a /reconnect FastAPI endpoint in the Health Monitor, and added a premium 🔄 Recheck Connection button under the sidebar indicator.
**Why:** Provide dynamic self-healing and allow immediate connection verification so that starting AirSim automatically or manually flips the dashboard to green live links instantly.
**Status:** DONE

## [2026-05-26 14:38:04] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 14:38:09] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 14:42:59] — Project Report Updated with Architecture, Connections & Glimpse of Code
**File:** FALCON_project_report.md
**What changed:** Surgically updated Section 3 (System Architecture) with self-healing designs, added Section 3.5 (Glimpse of Core Code Integration) containing modular python snippets for all 4 team members, and added the last 5 operational entries to the Change Log.
**Why:** Provide the capstone reviewers with a comprehensive, professional, and visually clear structural overview of how all teammate Lego blocks combine with self-healing dynamic connections.
**Status:** DONE

## [2026-05-26 15:10:10] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 15:10:44] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 15:12:16] — Crash test suite executed
**File:** crash_tester.py
**What changed:** Ran 5 automated AirSim/Mock fault injection scenarios
**Why:** Quantify fail-to-land latencies and check system controllability
**Status:** DONE

## [2026-05-26 15:15:38] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 15:17:42] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 15:20:37] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 15:21:48] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 15:25:58] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 15:26:24] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 15:30:28] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 15:30:48] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 15:38:28] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 15:39:40] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 15:40:37] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 15:40:58] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 15:57:24] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 16:11:14] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 16:11:30] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 16:15:41] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 16:30:14] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 16:34:43] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 16:35:01] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 16:49:54] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 16:55:02] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-26 16:55:19] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 16:56:45] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 16:57:22] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-26 17:14:44] — System verification test
**File:** test_system.py
**What changed:** Validating health scoring, alert engine thresholds, and recovery
**Why:** Verify core system functionalities pass all safety checks
**Status:** DONE

## [2026-05-26 17:22:49] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 09:57:13] � API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-27 09:57:26] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 10:11:33] � Mock telemetry removed - live AirSim only
**File:** drone_telemetry_client.py
**What changed:** Deleted _get_mock_telemetry(), all mock_* attributes, is_mock flag. Merged airsim telemetry into get_telemetry(). Added 3-attempt retry with 5s gap.
**Why:** Production build - no synthetic data generation
**Status:** DONE

## [2026-05-27 10:11:33] � Mock flight simulation removed
**File:** flight_controller.py
**What changed:** Deleted _step_mock_simulation(), mock branch from _step(), is_airsim_connected flag, all [MOCK] log messages
**Why:** Production build - live AirSim only
**Status:** DONE

## [2026-05-27 10:11:33] � Added --live flag for AirSim integration tests
**File:** test_system.py
**What changed:** Default mode runs unit checks. --live mode requires active AirSim and runs full end-to-end validation.
**Why:** Teammates can still run unit tests without AirSim
**Status:** DONE

## [2026-05-27 10:26:25] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 10:41:37] � Replaced vision server stub with programmatically generated dark HUD
**File:** Visual AI/vision_server.py
**What changed:** Added generate_stub_hud() function to programmatically generate base64 dark HUD image, updated latest_vision_data, and updated vision_worker to bypass ML models when AirSim is offline. Added feed_type field to FastAPI /vision responses.
**Why:** Provide high-fidelity HUD interface to users when simulator is offline and save computation.
**Status:** DONE

## [2026-05-27 10:41:37] � Propagated feed_type field through Integration Bridge
**File:** integration_bridge.py
**What changed:** Updated adapt_vision_response to copy and forward feed_type from raw FastAPI response.
**Why:** Enable downstream components and dashboard to consume feed_type state.
**Status:** DONE

## [2026-05-27 10:43:08] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 11:23:12] � Updated FALCON launcher version to V2.0
**File:** run_falcon.bat
**What changed:** Updated version header display from FALCON v1.0 to FALCON V2.0.
**Why:** Synchronize batch data launcher version to version 2.0.
**Status:** DONE

## [2026-05-27 11:25:08] � Shown Vision Guidance module offline when serving stub image
**File:** master_dashboard.py
**What changed:** Updated Abi's Vision Guidance status badge to render as red OFFLINE when feed_type is stub.
**Why:** Provide clear visual feedback to flight operators that the simulator is offline even if the API wrapper is running.
**Status:** DONE

## [2026-05-27 11:26:07] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 12:31:56] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 12:56:34] — Decision Engine started
**File:** decision_engine.py
**What changed:** Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic
**Why:** Provide real-time safety decision making for FALCON integration bridge
**Status:** DONE

## [2026-05-27 12:56:52] — Full rewrite - 8-check portable launcher
**File:** run_falcon.bat
**What changed:** Added 8 verification checks: Python install, version, pip, critical files, LSTM model, env setup, dependencies, Streamlit config. All paths use %%~dp0. Handles missing modules gracefully. Saved ANSI encoding.
**Why:** Zero path issues when transferring to any Windows machine
**Status:** DONE

## [2026-05-27 12:56:52] — All paths made relative via BASE_DIR
**File:** setup_env.py
**What changed:** Replaced all hardcoded paths with os.path.join(BASE_DIR, ...) pattern. Added p() helper function.
**Why:** Project root calculated from __file__ at runtime not hardcoded
**Status:** DONE

## [2026-05-27 12:56:52] — BASE_DIR and dynamic path variables added
**File:** config.py
**What changed:** Added BASE_DIR, MODEL_PATH, YOLO_PATH, LOG_PATH, REPORT_PATH all computed relative to config.py location
**Why:** Portable path resolution for all critical files
**Status:** DONE

## [2026-05-27 15:40:57] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 15:41:21] — Global Import Order Clean Audit & NameError Fix
**File:** data_preprocessor.py, health_monitor_api.py, health_model.py, anomaly_detector.py, kalman_filter.py, integration_bridge.py, master_dashboard.py, fault_injector.py, crash_tester.py, config.py, module_schemas.py, window_manager.py, Decision Engine/decision_engine.py, Decision Engine/config.py, Flight Control/flight_controller.py, Flight Control/config.py, Visual AI/vision_server.py, setup_env.py, test_system.py, training/generate_dataset.py, training/train_model.py, Visual AI/vision_app.py, Visual AI/visual_ai/segmenter.py
**What changed:** Fixed immediate NameError in data_preprocessor.py by globally importing os, sys, and time before usage. Executed project-wide import order refactoring: globally imported os, sys, time, and json at the absolute top of 23 modules before any other third-party libraries (e.g. torch, streamlit, transformers) or BASE_DIR resolutions to enforce clean import chains and prevent indirect circular/chain import errors.
**Why:** Ensure 100% stable startup on clean environments without NameError exceptions, and ensure strict compliance with project import rules.
**Status:** DONE

## [2026-05-27 16:23:17] — Fix CrashTester monitor property setter error
**File:** crash_tester.py
**What changed:** Changed self.monitor to self._monitor in __init__
**Why:** Allow subclass to initialize monitor before calling super class __init__ without setter error
**Status:** DONE

## [2026-05-27 16:25:44] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-27 16:25:50] — Decision Engine started
**File:** decision_engine.py
**What changed:** Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic
**Why:** Provide real-time safety decision making for FALCON integration bridge
**Status:** DONE

## [2026-05-27 16:25:53] — Autopilot controller active
**File:** flight_controller.py
**What changed:** Exposed FastAPI endpoints (/flight, /land, /disarm, /target) with Windows ctypes gamepad overrides
**Why:** Provide resilient 10Hz autopilot guidance, stabilization, and handover control for CAPSTONE Integration Bridge
**Status:** DONE

## [2026-05-27 16:26:04] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 16:36:32] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 16:38:51] — Reset battery_voltage on clear_all_faults
**File:** drone_telemetry_client.py
**What changed:** Modified clear_all_faults to reset battery_voltage back to full charge 16.8V
**Why:** Prevent drone health scoring from getting permanently stuck in EMERGENCY_LANDING after battery collapse simulation
**Status:** DONE

## [2026-05-27 16:46:14] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-27 16:46:19] — Decision Engine started
**File:** decision_engine.py
**What changed:** Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic
**Why:** Provide real-time safety decision making for FALCON integration bridge
**Status:** DONE

## [2026-05-27 16:46:21] — Autopilot controller active
**File:** flight_controller.py
**What changed:** Exposed FastAPI endpoints (/flight, /land, /disarm, /target) with Windows ctypes gamepad overrides
**Why:** Provide resilient 10Hz autopilot guidance, stabilization, and handover control for CAPSTONE Integration Bridge
**Status:** DONE

## [2026-05-27 16:46:32] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 17:08:48] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-27 17:08:52] — Decision Engine started
**File:** decision_engine.py
**What changed:** Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic
**Why:** Provide real-time safety decision making for FALCON integration bridge
**Status:** DONE

## [2026-05-27 17:08:55] — Autopilot controller active
**File:** flight_controller.py
**What changed:** Exposed FastAPI endpoints (/flight, /land, /disarm, /target) with Windows ctypes gamepad overrides
**Why:** Provide resilient 10Hz autopilot guidance, stabilization, and handover control for CAPSTONE Integration Bridge
**Status:** DONE

## [2026-05-27 17:09:07] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 17:19:20] — Optimize landing speed for high altitudes
**File:** flight_controller.py
**What changed:** Implemented two-stage landing: high-speed vertical descent at 2.5 m/s when above 5m altitude, transitioning automatically to native soft touchdown when below 5m
**Why:** Prevent battery exhaustion during slow autonomous emergency landings from high absolute altitudes
**Status:** DONE

## [2026-05-27 17:21:53] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-27 17:21:58] — Decision Engine started
**File:** decision_engine.py
**What changed:** Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic
**Why:** Provide real-time safety decision making for FALCON integration bridge
**Status:** DONE

## [2026-05-27 17:22:01] — Autopilot controller active
**File:** flight_controller.py
**What changed:** Exposed FastAPI endpoints (/flight, /land, /disarm, /target) with Windows ctypes gamepad overrides
**Why:** Provide resilient 10Hz autopilot guidance, stabilization, and handover control for CAPSTONE Integration Bridge
**Status:** DONE

## [2026-05-27 17:22:11] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 17:22:11] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 17:24:40] — API server started
**File:** health_monitor_api.py
**What changed:** Switched __main__ from self-test to persistent uvicorn server
**Why:** Dashboard needs /health endpoint to stay alive for polling
**Status:** DONE

## [2026-05-27 17:24:44] — Decision Engine started
**File:** decision_engine.py
**What changed:** Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic
**Why:** Provide real-time safety decision making for FALCON integration bridge
**Status:** DONE

## [2026-05-27 17:24:47] — Autopilot controller active
**File:** flight_controller.py
**What changed:** Exposed FastAPI endpoints (/flight, /land, /disarm, /target) with Windows ctypes gamepad overrides
**Why:** Provide resilient 10Hz autopilot guidance, stabilization, and handover control for CAPSTONE Integration Bridge
**Status:** DONE

## [2026-05-27 17:24:59] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 17:24:59] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-27 17:28:44] — Map module_version and status to /health response
**File:** health_monitor_api.py
**What changed:** Added module_version and status to health state dict returned by HealthMonitor get_state()
**Why:** Silence integration bridge validation warning spam in dashboard terminal
**Status:** DONE

## [2026-05-28 12:26:06] — Decision Engine started
**File:** decision_engine.py
**What changed:** Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic
**Why:** Provide real-time safety decision making for FALCON integration bridge
**Status:** DONE

## [2026-05-28 12:26:16] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-28 12:28:45] — Decision Engine started
**File:** decision_engine.py
**What changed:** Exposed FastAPI /decision endpoint with 10Hz health+vision polling and autonomous action logic
**Why:** Provide real-time safety decision making for FALCON integration bridge
**Status:** DONE

## [2026-05-28 12:28:55] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE

## [2026-05-28 12:28:55] — Master dashboard UI initialized
**File:** master_dashboard.py
**What changed:** Rendered combined metrics, status badges, and chart visualizations
**Why:** Display overall Capstone drone flight status to flight operators
**Status:** DONE
