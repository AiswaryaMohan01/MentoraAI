@echo off
setlocal
pushd "%~dp0.."
if errorlevel 1 (
    echo [ERROR] Frontend directory not found.
    exit /b 1
)

echo ====================================
echo  Starting MentoraAI Frontend
echo ====================================
echo.

REM Check if node_modules exists
if not exist "node_modules\" (
    echo [ERROR] node_modules not found!
    echo Please run frontend\scripts\SETUP_FRONTEND.bat first
    popd
    pause
    exit /b 1
)

echo Starting Next.js development server...
echo.
echo Frontend will be available at:
echo   - http://localhost:3000 (or 3001 if 3000 is busy)
echo.
echo Press Ctrl+C to stop the server
echo.

npm run dev
set "script_exit=%errorlevel%"
popd
endlocal & exit /b %script_exit%
