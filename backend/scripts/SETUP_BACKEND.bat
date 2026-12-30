@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "BACKEND_DIR=%SCRIPT_DIR%.."
pushd "%BACKEND_DIR%"
if errorlevel 1 (
    echo [ERROR] Backend directory not found.
    exit /b 1
)

echo ====================================
echo  MentoraAI - Backend Setup
echo ====================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Please install Python 3.8 or higher.
    popd
    pause
    exit /b 1
)

echo [1/4] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo [ERROR] Failed to create virtual environment
    popd
    pause
    exit /b 1
)

call venv\Scripts\activate.bat
echo [2/4] Virtual environment activated

echo [3/4] Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    popd
    pause
    exit /b 1
)

echo [4/4] Creating database tables...
python scripts\database\create_tables.py
if errorlevel 1 echo [WARNING] Table creation had issues
python scripts\database\migrate_qa_table.py
if errorlevel 1 echo [WARNING] QA migration had issues

popd
endlocal
echo.
echo ====================================
echo  Backend Setup Complete!
echo ====================================
echo.
echo Next step:
echo  Run backend\scripts\START_BACKEND.bat
pause
