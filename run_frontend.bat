@echo off
cd /d "%~dp0frontend"
echo.
echo ====================================
echo  React Frontend Service
echo ====================================
echo.
echo URL: http://localhost:5173
echo.
echo Starting Vite dev server...
echo (Press CTRL+C to stop)
echo.

REM Check if node_modules exist
if not exist "node_modules" (
    echo Installing dependencies...
    call npm install
    echo.
)

npm run dev

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Frontend failed to start
    echo Please check:
    echo 1. Node.js is installed
    echo 2. Dependencies are installed: npm install
    echo 3. No other process is using port 5173
    echo.
)

pause
