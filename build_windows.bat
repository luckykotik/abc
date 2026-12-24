@echo off
setlocal
cd /d "%~dp0"

echo [1/5] Checking virtual environment...
if not exist ".venv\Scripts\python.exe" (
    echo ERROR: .venv was not found.
    echo Run setup_windows.bat to create the environment.
    echo Then run this build script again.
    pause
    exit /b 1
)
call ".venv\Scripts\activate.bat"
python --version
if errorlevel 1 goto error

echo [2/5] Installing project dependencies and PyInstaller...
python -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto error
python -m pip install -r requirements.txt pyinstaller pyinstaller-hooks-contrib
if errorlevel 1 goto error

echo [3/5] Removing previous build files...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist UchebnyCentr.spec del /q UchebnyCentr.spec

echo [4/5] Building Windows executable...
REM Kivy has its own PyInstaller hook. Do NOT use --collect-all kivy here.
python -m PyInstaller --noconfirm --clean --windowed --onedir --name "UchebnyCentr" --collect-all sqlalchemy main.py
if errorlevel 1 goto error

echo [5/5] Build completed.
echo Executable: dist\UchebnyCentr\UchebnyCentr.exe
echo Copy the entire UchebnyCentr folder when distributing the application.
pause
exit /b 0

:error
echo Build failed. Review the error messages above.
pause
exit /b 1
