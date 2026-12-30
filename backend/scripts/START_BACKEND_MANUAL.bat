@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%..\.."
set "BACKEND_DIR=%PROJECT_ROOT%\backend"

if not exist "%PROJECT_ROOT%\venv\Scripts\activate.bat" (
    echo [ERROR] Root virtual environment not found!
    exit /b 1
)
call "%PROJECT_ROOT%\venv\Scripts\activate.bat"

pushd "%BACKEND_DIR%"
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
set "script_exit=%errorlevel%"
popd
endlocal & exit /b %script_exit%
