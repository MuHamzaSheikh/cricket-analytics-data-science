@echo off
cd /d "%~dp0"
echo.
echo ====================================
echo  FastAPI Backend Service
echo ====================================
echo.
echo URL: http://127.0.0.1:8000
echo Docs: http://127.0.0.1:8000/docs
echo.
echo Starting Uvicorn server...
echo (Press CTRL+C to stop)
echo.

python -m uvicorn api:app --host 127.0.0.1 --port 8000 --reload

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Backend failed to start
    echo Please check:
    echo 1. Python is installed
    echo 2. Dependencies are installed: pip install fastapi uvicorn pandas scikit-learn joblib
    echo 3. Cricket data files exist at: c:\Users\HP\Downloads\archive (12)\Cricket statsguru-data
    echo.
)

pause
