@echo off
REM Start MentoraAI Backend and Frontend

setlocal enabledelayedexpansion

echo.
echo ╔══════════════════════════════════════════════════════╗
echo ║  MENTORA AI - FULL STACK STARTUP                    ║
echo ╚══════════════════════════════════════════════════════╝
echo.

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%..\.."

REM Get project root
REM set PROJECT_ROOT=C:\Users\aiswa\OneDrive\Desktop\MentoraAI

echo [1/4] Stopping any existing processes...
taskkill /F /IM python.exe >nul 2>&1
taskkill /F /IM node.exe >nul 2>&1
timeout /t 2 >nul

echo [2/4] Starting Backend (FastAPI on port 8000)...
cd /d "%PROJECT_ROOT%\backend"
start "MentoraAI Backend" cmd /k "python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
timeout /t 15 >nul

echo [3/4] Starting Frontend (Next.js on port 3000)...
cd /d "%PROJECT_ROOT%\frontend"
start "MentoraAI Frontend" cmd /k "npm run dev"
timeout /t 10 >nul

echo.
echo ╔══════════════════════════════════════════════════════╗
echo ║  ✓ STARTUP COMPLETE                                 ║
echo ╚══════════════════════════════════════════════════════╝
echo.
echo 🌐 Frontend:  http://localhost:3000
echo 🔧 Backend:   http://127.0.0.1:8000
echo 📚 API Docs:  http://127.0.0.1:8000/docs
echo.
echo 📧 Login:
echo    Use a locally registered account
echo.
pause
