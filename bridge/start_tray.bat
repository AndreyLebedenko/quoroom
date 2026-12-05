@echo off
set "PYTHONPATH=%~dp0"
set "PYTHONW=%~dp0\.venv\Scripts\pythonw.exe"
if not exist "%PYTHONW%" (
    echo Pythonw not found. Did you set up the virtual environment?
    pause
    exit /b 1
)
start "" "%PYTHONW%" -m quoroomtray
