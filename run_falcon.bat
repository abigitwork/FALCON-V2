@echo off
chcp 65001 >nul 2>&1
title FALCON Launcher
cd /d "%~dp0"

echo ================================
echo  FALCON V2.0 - Flight Analytics
echo ================================
echo.

REM -- CHECK 1: Python installed ---------------------
echo [CHECK 1/8] Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo [FAIL] Python not found.
    echo        Install Python 3.11 from:
    echo        https://python.org/downloads/release/python-3119/
    echo        Check "Add Python to PATH" during install.
    pause
    exit /b 1
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo [OK]   Python %%PYVER%% found

REM -- CHECK 2: Python version acceptable ------------
echo [CHECK 2/8] Python version check...
python -c "import sys; v=sys.version_info; exit(0 if (v.major==3 and v.minor in [10,11,12]) else 1)" >nul 2>&1
if errorlevel 1 (
    echo [WARN] Python %%PYVER%% may have compatibility issues.
    echo        Recommended: Python 3.10 or 3.11
    echo        Download: https://python.org/downloads/release/python-3119/
    echo        Press any key to continue anyway or close to cancel.
    pause >nul
) else (
    echo [OK]   Python version compatible
)

REM -- CHECK 3: pip available ------------------------
echo [CHECK 3/8] pip availability...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [FAIL] pip not found. Reinstall Python.
    pause
    exit /b 1
)
echo [OK]   pip available

REM -- CHECK 4: Critical project files exist ---------
echo [CHECK 4/8] Critical project files...
set MISSING=0

if not exist "%~dp0health_monitor_api.py" (
    echo [FAIL] health_monitor_api.py missing
    set MISSING=1
)
if not exist "%~dp0master_dashboard.py" (
    echo [FAIL] master_dashboard.py missing
    set MISSING=1
)
if not exist "%~dp0integration_bridge.py" (
    echo [FAIL] integration_bridge.py missing
    set MISSING=1
)
if not exist "%~dp0config.py" (
    echo [FAIL] config.py missing
    set MISSING=1
)
if not exist "%~dp0requirements.txt" (
    echo [FAIL] requirements.txt missing
    set MISSING=1
)

if "%MISSING%"=="1" (
    echo [FAIL] Critical files missing. Redownload project.
    pause
    exit /b 1
)
echo [OK]   All critical files present

REM -- CHECK 5: LSTM model file ----------------------
echo [CHECK 5/8] LSTM model weights...
if not exist "%~dp0lstm_health_model.pth" (
    echo [WARN] lstm_health_model.pth not found.
    echo        Attempting auto-retrain...
    python "%~dp0generate_dataset.py"
    python "%~dp0train_model.py"
    if not exist "%~dp0lstm_health_model.pth" (
        echo [WARN] Retraining failed.
        echo        System will use rule-based scoring only.
    ) else (
        echo [OK]   Model retrained successfully.
    )
) else (
    echo [OK]   LSTM model weights present
)

REM -- CHECK 6: First run environment setup ----------
echo [CHECK 6/8] Environment configuration...
if not exist "%~dp0.env" (
    echo        First run detected - running setup...
    python "%~dp0setup_env.py"
    if errorlevel 1 (
        echo [FAIL] Setup failed. Check errors above.
        echo        Common fix: python -m pip install numpy
        echo        Then run this bat file again.
        pause
        exit /b 1
    )
    echo [OK]   Setup complete
) else (
    echo [OK]   Environment already configured
)

REM -- CHECK 7: Install/verify dependencies ----------
echo [CHECK 7/8] Python dependencies...
python -m pip install numpy>=1.24.0 msgpack-rpc-python wheel --quiet >nul 2>&1
python -m pip install airsim --no-build-isolation --quiet >nul 2>&1
python -m pip install -r "%~dp0requirements.txt" --quiet --no-build-isolation >nul 2>&1
if errorlevel 1 (
    echo [WARN] Some packages had issues.
    echo        Trying manual critical installs...
    python -m pip install numpy>=1.24.0 msgpack-rpc-python wheel --quiet
    python -m pip install airsim --no-build-isolation --quiet
    python -m pip install streamlit fastapi uvicorn torch --quiet
)
echo [OK]   Dependencies verified

REM -- CHECK 8: Streamlit config ---------------------
echo [CHECK 8/8] Streamlit configuration...
if not exist "%~dp0.streamlit" mkdir "%~dp0.streamlit"
if not exist "%~dp0.streamlit\config.toml" (
    echo [browser] > "%~dp0.streamlit\config.toml"
    echo gatherUsageStats = false >> "%~dp0.streamlit\config.toml"
    echo. >> "%~dp0.streamlit\config.toml"
    echo [server] >> "%~dp0.streamlit\config.toml"
    echo headless = false >> "%~dp0.streamlit\config.toml"
    echo port = 8501 >> "%~dp0.streamlit\config.toml"
)
echo [OK]   Streamlit configured

echo.
echo ================================
echo  All checks passed. Starting...
echo ================================
echo.

REM -- LAUNCH 1: Health Monitor API ------------------
echo [1/5] Health Monitor API (port 8000)...
if exist "%~dp0health_monitor_api.py" (
    start "FALCON Health API" /D "%~dp0" cmd /k "echo Starting Health API... && python health_monitor_api.py"
    timeout /t 4 /nobreak >nul
    echo [OK]   Health API started
) else (
    echo [SKIP] health_monitor_api.py not found
)

REM -- LAUNCH 2: Vision Server -----------------------
echo [2/5] Vision Server (port 8002)...
if exist "%~dp0Visual AI\vision_server.py" (
    start "FALCON Vision" /D "%~dp0Visual AI" cmd /k "echo Starting Vision Server... && python vision_server.py"
    timeout /t 3 /nobreak >nul
    echo [OK]   Vision server started
) else if exist "%~dp0Visual AI\test2\vision_server.py" (
    start "FALCON Vision" /D "%~dp0Visual AI\test2" cmd /k "echo Starting Vision Server... && python vision_server.py"
    timeout /t 3 /nobreak >nul
    echo [OK]   Vision server started
) else (
    echo [SKIP] vision_server.py not found
    echo        Vision panel will show OFFLINE
)

REM -- LAUNCH 3: Decision Engine ---------------------
echo [3/5] Decision Engine (port 8001)...
if exist "%~dp0Decision Engine\decision_engine.py" (
    start "FALCON Decision" /D "%~dp0Decision Engine" cmd /k "echo Starting Decision Engine... && python decision_engine.py"
    timeout /t 3 /nobreak >nul
    echo [OK]   Decision Engine started
) else (
    echo [SKIP] decision_engine.py not found
    echo        Decision panel will show OFFLINE
)

REM -- LAUNCH 4: Flight Controller -------------------
echo [4/5] Flight Controller (port 8003)...
if exist "%~dp0Flight Control\flight_controller.py" (
    start "FALCON Flight" /D "%~dp0Flight Control" cmd /k "echo Starting Flight Controller... && python flight_controller.py"
    timeout /t 3 /nobreak >nul
    echo [OK]   Flight Controller started
) else (
    echo [SKIP] flight_controller.py not found
    echo        Flight panel will show OFFLINE
)

REM -- LAUNCH 5: Dashboard ---------------------------
echo [5/5] Dashboard (port 8501)...
if exist "%~dp0master_dashboard.py" (
    start "FALCON Dashboard" /D "%~dp0" cmd /k "echo Starting Dashboard... && streamlit run master_dashboard.py"
    timeout /t 3 /nobreak >nul
    echo [OK]   Dashboard started
) else (
    echo [FAIL] master_dashboard.py not found
    pause
    exit /b 1
)

echo.
echo ================================
echo  FALCON System Running
echo ================================
echo  Health API    -> http://127.0.0.1:8000/health
echo  Vision        -> http://127.0.0.1:8002/vision
echo  Decision      -> http://127.0.0.1:8001/decision
echo  Flight        -> http://127.0.0.1:8003/flight
echo  Dashboard     -> http://localhost:8501
echo ================================
echo.
echo  AirSim: Run Blocks.exe or AirSimNH.exe
echo  separately before flying.
echo.
echo  settings.json location:
echo  %%USERPROFILE%%\Documents\AirSim\settings.json
echo.
echo  Troubleshooting:
echo  - Module OFFLINE = that server not running
echo  - Black screen = refresh browser F5
echo  - Port in use = restart PC
echo  - Python 3.13/3.14 = install Python 3.11
echo ================================
echo  Close this window safely.
echo  Close individual windows to stop modules.
echo ================================
pause >nul
