@echo off
echo ====================================
echo  Python 3.12 Compatibility Fix
echo ====================================
echo.
echo Fixing pydantic/langsmith compatibility issues...
echo.

pushd "%~dp0.."
cd backend
call venv\Scripts\activate

echo [1/4] Upgrading langchain ecosystem for Python 3.12...
pip install --upgrade --force-reinstall ^
    langchain-core ^
    langchain ^
    langchain-openai ^
    langchain-community ^
    langchain-text-splitters ^
    langsmith

echo.
echo [2/4] Ensuring pydantic 2.x is properly installed...
pip install --upgrade --force-reinstall pydantic==2.10.6 pydantic-core==2.27.2

echo.
echo [3/4] Testing imports...
python -c "from langchain_text_splitters import RecursiveCharacterTextSplitter; print('✓ langchain imports work')"
python -c "from langchain_openai import OpenAIEmbeddings; print('✓ OpenAI embeddings work')"
python -c "from fastapi import FastAPI; print('✓ FastAPI works')"

echo.
echo [4/4] Testing app startup...
echo.
echo If this works, you'll see "FastAPI initialized successfully"
python -c "from app.main import app; print('✓ FastAPI initialized successfully')" 2>nul
if errorlevel 1 (
    echo.
    echo Trying alternative fix: Disable LangSmith tracing...
    echo.
    
    REM Add environment variable to .env
    findstr /C:"LANGCHAIN_TRACING_V2" .env >nul 2>&1
    if errorlevel 1 (
        echo LANGCHAIN_TRACING_V2=false >> .env
        echo ✓ Disabled LangSmith tracing in .env
    )
)

echo.
echo ====================================
echo  Fix Complete!
echo ====================================
echo.
echo Now try: cmd /c "START_BACKEND.bat"
echo.
pause
