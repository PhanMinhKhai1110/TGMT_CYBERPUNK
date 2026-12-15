@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "GAME_PY=python"
if exist ".venv\Scripts\python.exe" set "GAME_PY=.venv\Scripts\python.exe"
"%GAME_PY%" -B main.py %*
if errorlevel 1 (
    echo Game failed to start or closed unexpectedly. Check setup.bat and the messages above.
    pause
    exit /b 1
)
exit /b 0
