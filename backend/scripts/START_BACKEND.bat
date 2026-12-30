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
echo  Starting MentoraAI Backend Server
echo ====================================

if not exist "venv\" (
    echo [ERROR] Virtual environment not found!
    echo Please run backend\scripts\SETUP_BACKEND.bat first
    popd
    pause
    exit /b 1
)

call venv\Scripts\activate.bat
python scripts\database\create_tables.py
if errorlevel 1 echo [WARNING] Table creation had issues
python scripts\database\migrate_qa_table.py
if errorlevel 1 echo [WARNING] QA migration had issues

echo Starting FastAPI server...
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
set "script_exit=%errorlevel%"
popd
endlocal & exit /b %script_exit%
