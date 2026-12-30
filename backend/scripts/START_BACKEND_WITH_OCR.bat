@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "BACKEND_DIR=%SCRIPT_DIR%.."
pushd "%BACKEND_DIR%"

if defined TESSERACT_PATH set "PATH=%PATH%;%TESSERACT_PATH%"
if defined POPPLER_PATH set "PATH=%PATH%;%POPPLER_PATH%"

if not exist "venv\Scripts\activate.bat" (
    echo [ERROR] Backend virtual environment not found.
    popd
    pause
    exit /b 1
)
call venv\Scripts\activate.bat

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
set "script_exit=%errorlevel%"
popd
endlocal & exit /b %script_exit%
