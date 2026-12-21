@echo off
rem Double-click in Explorer: the first time it installs what the engine needs, then it opens the onboarding in your browser.
rem Close this window to stop; your answers are saved, and the next double-click continues where you left off.
cd /d "%~dp0"
set "PYTHONUTF8=1"
echo Framing You Editing Machine: onboarding
echo.
if not exist ".venv\Scripts\python.exe" (
  echo First start: installing, this takes a few minutes...
  powershell -NoProfile -ExecutionPolicy Bypass -File "setup\install.ps1"
  if errorlevel 1 (
    echo.
    echo The install stopped. Read the message above, fix it, then double-click again.
    pause
    exit /b 1
  )
)
".venv\Scripts\python.exe" engine\cli.py onboard
pause
