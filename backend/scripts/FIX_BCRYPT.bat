@echo off
echo ====================================
echo Fixing bcrypt for Python 3.12
echo ====================================
echo.

pushd "%~dp0.."
call venv\Scripts\activate.bat

echo [1/2] Uninstalling bcrypt and passlib...
pip uninstall -y bcrypt passlib

echo.
echo [2/2] Reinstalling with compatible versions...
pip install --no-cache-dir bcrypt==4.0.1 passlib[bcrypt]==1.7.4

echo.
echo ====================================
echo Fix complete! Please restart backend
echo ====================================
pause
