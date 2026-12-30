@echo off
echo ====================================
echo  Installing HuggingFace Embeddings
echo ====================================
echo.

pushd "%~dp0.."

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Installing sentence-transformers and langchain-huggingface...
pip install sentence-transformers langchain-huggingface

echo.
echo ====================================
echo  ✅ Installation Complete!
echo ====================================
echo.
echo Now using FREE local embeddings (no API needed)
echo Please restart your backend server.
echo.
pause
