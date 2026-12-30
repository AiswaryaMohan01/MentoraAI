@echo off
echo ====================================
echo  Force Install Sentence Transformers
echo ====================================
echo.

pushd "%~dp0.."

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Uninstalling old versions...
pip uninstall -y sentence-transformers langchain-huggingface

echo.
echo Installing fresh...
pip install --upgrade sentence-transformers langchain-huggingface

echo.
echo Verifying installation...
python -c "import sentence_transformers; print('✅ Version:', sentence_transformers.__version__)"

echo.
echo ====================================
echo  Installation Complete!
echo  Please restart backend now.
echo ====================================
pause
