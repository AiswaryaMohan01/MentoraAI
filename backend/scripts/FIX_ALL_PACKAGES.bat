@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "BACKEND_DIR=%SCRIPT_DIR%.."
pushd "%BACKEND_DIR%"

echo ====================================
echo  Complete Backend Dependencies Fix
echo ====================================
echo.
echo This will reinstall ALL packages properly for Python 3.12
echo.
pause

echo [1/6] Activating virtual environment...
call venv\Scripts\activate

echo.
echo [2/6] Upgrading pip and build tools...
python -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo [ERROR] Failed to upgrade pip
    pause
    exit /b 1
)

echo.
echo [3/6] Uninstalling problematic binary packages...
pip uninstall -y psycopg2 psycopg2-binary pydantic pydantic-core pydantic-settings orjson chromadb langchain langchain-community langchain-openai langchain-core

echo.
echo [4/6] Installing binary packages with precompiled wheels...
pip install --no-cache-dir psycopg2-binary
pip install --no-cache-dir pydantic-core==2.27.2
pip install --no-cache-dir pydantic==2.10.6
pip install --no-cache-dir pydantic-settings
pip install --no-cache-dir orjson
if errorlevel 1 (
    echo [ERROR] Failed to install binary packages
    pause
    exit /b 1
)

echo.
echo [5/6] Installing all other dependencies from requirements.txt...
pip install --no-cache-dir -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install requirements
    pause
    exit /b 1
)

echo.
echo [6/6] Verifying installation...
echo.
echo Checking critical packages:
python -c "import psycopg2; print('✓ psycopg2')" 2>nul || echo "✗ psycopg2 FAILED"
python -c "import pydantic; print('✓ pydantic')" 2>nul || echo "✗ pydantic FAILED"
python -c "import orjson; print('✓ orjson')" 2>nul || echo "✗ orjson FAILED"
python -c "import fastapi; print('✓ fastapi')" 2>nul || echo "✗ fastapi FAILED"
python -c "import langchain; print('✓ langchain')" 2>nul || echo "✗ langchain FAILED"
python -c "import chromadb; print('✓ chromadb')" 2>nul || echo "✗ chromadb FAILED"
python -c "import openai; print('✓ openai')" 2>nul || echo "✗ openai FAILED"

echo.
echo Creating database tables...
python scripts\database\create_tables.py
python scripts\database\migrate_qa_table.py

echo.
echo ====================================
echo  Installation Complete!
echo ====================================
echo.
echo All packages have been reinstalled.
echo Now run START_BACKEND.bat to start the server.
echo.
pause

popd
endlocal
