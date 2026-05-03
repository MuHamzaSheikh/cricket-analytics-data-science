@echo off
setlocal enabledelayedexpansion

echo.
echo ========================================
echo  CRICKET ANALYTICS - DIAGNOSTICS
echo ========================================
echo.

echo [1/8] Checking Python...
python --version >nul 2>&1
if %errorlevel% equ 0 (
    echo  ✓ Python is installed
    python --version
) else (
    echo  ✗ Python not found - install from https://www.python.org
)

echo.
echo [2/8] Checking Node.js...
node --version >nul 2>&1
if %errorlevel% equ 0 (
    echo  ✓ Node.js is installed
    node --version
) else (
    echo  ✗ Node.js not found - install from https://nodejs.org
)

echo.
echo [3/8] Checking npm...
npm --version >nul 2>&1
if %errorlevel% equ 0 (
    echo  ✓ npm is installed
    npm --version
) else (
    echo  ✗ npm not found
)

echo.
echo [4/8] Checking Python packages...
python -c "import fastapi; print('  ✓ FastAPI installed')" 2>nul || echo  ✗ FastAPI not found
python -c "import uvicorn; print('  ✓ Uvicorn installed')" 2>nul || echo  ✗ Uvicorn not found
python -c "import pandas; print('  ✓ Pandas installed')" 2>nul || echo  ✗ Pandas not found
python -c "import sklearn; print('  ✓ Scikit-learn installed')" 2>nul || echo  ✗ Scikit-learn not found
python -c "import joblib; print('  ✓ Joblib installed')" 2>nul || echo  ✗ Joblib not found

echo.
echo [5/8] Checking data files...
if exist "Cricket_data.csv" (
    echo  ✓ Cricket_data.csv found
) else (
    echo  ✗ Cricket_data.csv not found
)

if exist "Player_Data.csv" (
    echo  ✓ Player_Data.csv found
) else (
    echo  ✗ Player_Data.csv not found
)

if exist "c:\Users\HP\Downloads\archive (12)\Cricket statsguru-data" (
    echo  ✓ Cricket data source directory found
) else (
    echo  ✗ Cricket data source directory not found
)

echo.
echo [6/8] Checking ports...
netstat -ano | findstr ":8000 " >nul 2>&1
if %errorlevel% equ 0 (
    echo  ✗ Port 8000 is already in use
) else (
    echo  ✓ Port 8000 is available
)

netstat -ano | findstr ":5173 " >nul 2>&1
if %errorlevel% equ 0 (
    echo  ✗ Port 5173 is already in use
) else (
    echo  ✓ Port 5173 is available
)

echo.
echo [7/8] Testing Python module import...
python -c "
try:
    from cricket import CricketAnalyticsEngine
    print('  ✓ cricket.py module loads successfully')
except Exception as e:
    print(f'  ✗ Error loading cricket.py: {e}')
" 2>nul || echo  ✗ Failed to test cricket.py

echo.
echo [8/8] Testing API module import...
python -c "
try:
    from api import app, get_engine
    print('  ✓ api.py module loads successfully')
except Exception as e:
    print(f'  ✗ Error loading api.py: {e}')
" 2>nul || echo  ✗ Failed to test api.py

echo.
echo ========================================
echo  DIAGNOSTIC COMPLETE
echo ========================================
echo.
echo Next steps:
echo 1. Run: start_app.bat (to launch both services)
echo 2. Open: http://localhost:5173 (in your browser)
echo 3. Wait 30 seconds for data to load
echo.
echo If you see errors above, run:
echo   pip install fastapi uvicorn pandas scikit-learn joblib
echo   npm install
echo.

pause
