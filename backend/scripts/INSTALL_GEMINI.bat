@echo off
echo ====================================
echo  Installing Google Gemini Support
echo ====================================
echo.

pushd "%~dp0.."

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Installing Google Generative AI packages...
pip install google-generativeai langchain-google-genai

echo.
echo ====================================
echo  ✅ Installation Complete!
echo ====================================
echo.
echo Google Gemini is now configured.
echo Please restart your backend server.
echo.
pause
