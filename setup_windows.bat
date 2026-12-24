@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo EDUAPP - environment setup
echo ==========================================

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo Python 3.12 launcher was not found. Trying the default Python...
        py -m venv .venv
        if errorlevel 1 goto error
    )
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto error

echo Updating pip tools...
python -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto error

echo Installing project requirements...
python -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
echo Setup completed.
echo Start the application with: python main.py
pause
exit /b 0

:error
echo.
echo Setup failed. Keep the full error output for troubleshooting.
pause
exit /b 1
