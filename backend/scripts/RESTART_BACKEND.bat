@echo off
setlocal
echo ====================================
echo Restarting Backend Server
echo ====================================

REM Kill all python processes
taskkill /F /IM python.exe /T >nul 2>&1

REM Wait a moment
timeout /t 2 /nobreak >nul

set "SCRIPT_DIR=%~dp0"
set "BACKEND_DIR=%SCRIPT_DIR%.."
REM Start backend
start "MentoraAI Backend" cmd /k "pushd "%BACKEND_DIR%" && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

endlocal
echo.
echo Backend server restarting...
echo Wait 5 seconds then check http://localhost:8000/docs
echo.
pause
