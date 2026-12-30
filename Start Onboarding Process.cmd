@echo off
rem Double-click in Explorer: the first time it installs what the engine needs, then it opens the onboarding in your browser.
rem Close this window to stop; your answers are saved, and the next double-click continues where you left off.
cd /d "%~dp0"
set "PYTHONUTF8=1"
echo Framing You Editing Machine: onboarding
echo.
if not exist ".venv\Scripts\python.exe" (
  rem first what each program does, then their yes; exit code 3 means that it asked, anything else that it can not be installed here
  powershell -NoProfile -ExecutionPolicy Bypass -File "setup\install.ps1" -What
  if not errorlevel 3 (
    pause
    exit /b 1
  )
  echo.
  choice /c YN /m "Da / Yes = Y, Nu / No = N"
  if errorlevel 2 exit /b 0
  echo Installing, this takes 10-20 minutes and asks for no password...
  powershell -NoProfile -ExecutionPolicy Bypass -File "setup\install.ps1" -Yes
  if errorlevel 1 (
    echo.
    echo The install stopped. Read the message above, fix it, then double-click again.
    pause
    exit /b 1
  )
)
rem first the files, one thing at a time; the page opens when they are in
".venv\Scripts\python.exe" engine\cli.py materials
if errorlevel 4 goto visuals
if errorlevel 1 (
  echo.
  echo Your folder is open. Add what is asked for above, then double-click this file again.
  pause
  exit /b 0
)
:page
".venv\Scripts\python.exe" engine\cli.py onboard
pause
exit /b 0

rem everything is in: what will be drawn on their clip, then their yes
:visuals
echo.
choice /c YN /m "Da / Yes = Y, Nu / No = N"
if errorlevel 2 exit /b 0
".venv\Scripts\python.exe" engine\cli.py materials --yes
goto page
