@echo off
echo ====================================
echo  Fixing bcrypt Compatibility Issue
echo ====================================
echo.

pushd "%~dp0.."

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Uninstall current versions
echo.
echo Uninstalling current bcrypt and passlib...
pip uninstall -y bcrypt passlib

REM Install compatible versions
echo.
echo Installing compatible versions...
pip install "bcrypt==4.0.1" "passlib[bcrypt]==1.7.4"

echo.
echo ====================================
echo  ✅ bcrypt fix complete!
echo ====================================
echo.
echo Please restart your backend server (Ctrl+C in the backend terminal, then run START_BACKEND.bat again)
echo.
pause
