@echo off
echo Building Billing Management System Executable...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Install dependencies (runtime + build)
echo Installing dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-build.txt

REM Create executable
echo.
echo Creating executable...
pyinstaller --onefile --windowed --name "BillingSystem" --icon=NONE billing_app.py

echo.
echo Build complete! Executable is in the 'dist' folder.
echo.
pause
