@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "ENV_PY=.venv\Scripts\python.exe"
if exist "%ENV_PY%" goto install

py -3.12 -V >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -m venv .venv || goto fail
goto install

:fallback
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" || goto fail
python -m venv .venv || goto fail

:install
"%ENV_PY%" -m pip install -r requirements.txt || goto fail
"%ENV_PY%" -m pip check || goto fail
"%ENV_PY%" -B -c "import pygame, cv2, mediapipe, numpy; assert hasattr(mediapipe, 'solutions')" || goto fail
echo Setup complete. Run play.bat.
pause
exit /b 0

:fail
echo Setup failed. Check Python 3.12 x64, your connection and the messages above.
pause
exit /b 1
