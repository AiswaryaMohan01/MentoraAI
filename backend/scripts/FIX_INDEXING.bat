@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "BACKEND_DIR=%SCRIPT_DIR%.."
pushd "%BACKEND_DIR%"

echo Installing required packages...
pip install sentence-transformers langchain-huggingface psycopg2-binary --quiet
if errorlevel 1 (
    echo ERROR: Failed to install packages
    popd
    pause
    exit /b 1
)

echo Re-indexing stuck documents...
python scripts\rag\reindex_materials.py
set "script_exit=%errorlevel%"
popd
endlocal & exit /b %script_exit%
