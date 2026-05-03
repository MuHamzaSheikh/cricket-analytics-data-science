@echo off
REM Cricket Video Processing GUI Launcher
REM One-click launcher for the video processing application

echo.
echo 🏏 Cricket Video Processing System
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    echo Please install Python 3.7 or higher
    pause
    exit /b 1
)

REM Check if required packages are installed
python -c "import cv2" >nul 2>&1
if errorlevel 1 (
    echo ⚠️ OpenCV not found. Installing dependencies...
    pip install -r requirements.txt
)

REM Launch the GUI
echo Starting Video Processing GUI...
python cricket_video_gui.py

if errorlevel 1 (
    echo ❌ Error launching application
    pause
)

pause
