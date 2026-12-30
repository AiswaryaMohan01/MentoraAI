@echo off
setlocal
pushd "%~dp0.."
if errorlevel 1 (
    echo [ERROR] Frontend directory not found.
    exit /b 1
)

echo ====================================
echo  MentoraAI - Frontend Setup
echo ====================================
echo.

REM Check Node.js installation
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found! Please install Node.js 16 or higher.
    echo Download from: https://nodejs.org/
    popd
    pause
    exit /b 1
)

echo [1/2] Installing npm dependencies...
echo This may take a few minutes...
echo.
npm install
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    popd
    pause
    exit /b 1
)

popd
endlocal

echo.
echo ====================================
echo  Frontend Setup Complete!
echo ====================================
echo.
echo Next step:
echo  Run frontend\scripts\START_FRONTEND.bat to start the development server
echo.
pause
