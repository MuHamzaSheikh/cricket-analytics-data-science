@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ========================================
echo  CRICKET ANALYTICS - AUTO LAUNCHER
echo ========================================
echo.

REM Check if node_modules exist
if not exist "frontend\node_modules" (
    echo Installing frontend dependencies...
    cd frontend
    call npm install
    cd ..
)

REM Kill any existing processes on ports 8000 and 5173
echo Cleaning up any existing processes...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000 " 2^>nul') do (
    taskkill /PID %%a /F >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5173 " 2^>nul') do (
    taskkill /PID %%a /F >nul 2>&1
)

REM Start backend
echo.
echo Starting FastAPI backend on http://127.0.0.1:8000...
start "Cricket Backend - Port 8000" cmd /k "%~dp0run_backend.bat"

REM Wait for backend to initialize
timeout /t 6 /nobreak

REM Start frontend
echo.
echo Starting React frontend on http://localhost:5173...
start "Cricket Frontend - Port 5173" cmd /k "%~dp0run_frontend.bat"

REM Wait a moment
timeout /t 4 /nobreak

echo.
echo ========================================
echo  SERVICES STARTING
echo ========================================
echo.
echo Backend: http://127.0.0.1:8000
echo Frontend: http://localhost:5173
echo.
echo Waiting for services to respond...
echo.

REM Check if backend is responding
set "counter=0"
:retry
if !counter! equ 30 (
    echo WARNING: Services may still be starting
    echo You can manually check:
    echo   - Backend: http://127.0.0.1:8000/health
    echo   - Frontend: http://localhost:5173
    goto open_browser
)

timeout /t 1 /nobreak >nul

REM Try to access health endpoint using curl (more reliable than PowerShell)
curl -s http://127.0.0.1:8000/health >nul 2>&1
if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo  ✓ BACKEND ONLINE
    echo  ✓ FRONTEND STARTING
    echo ========================================
    echo.
    goto open_browser
)

set /a counter+=1
goto retry

:open_browser
echo Opening browser to http://localhost:5173 in 3 seconds...
timeout /t 3 /nobreak >nul
start http://localhost:5173

echo.
echo ========================================
echo  LAUNCH COMPLETE
echo ========================================
echo.
echo Both service windows will remain open.
echo Close them to stop the application.
echo.
echo Troubleshooting:
echo - If data doesn't load, wait 30 more seconds
echo - Check backend window for any errors
echo - If ports are busy, restart your computer
echo.
pause
