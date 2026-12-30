@echo off
echo ====================================
echo  Switching to Google Gemini API
echo ====================================
echo.

pushd "%~dp0.."

REM Activate virtual environment
echo [1/3] Activating virtual environment...
call venv\Scripts\activate.bat

REM Install Google Generative AI
echo.
echo [2/3] Installing Google Generative AI SDK...
pip install google-generativeai langchain-google-genai

echo.
echo [3/3] Installation complete!
echo.
echo ====================================
echo Next steps:
echo 1. Get your API key from: https://aistudio.google.com/api-keys
echo 2. Update backend\.env file:
echo    - Change OPENAI_API_KEY to GOOGLE_API_KEY
echo    - Add your Google API key
echo 3. Run the provided Python script to update code
echo ====================================
pause
