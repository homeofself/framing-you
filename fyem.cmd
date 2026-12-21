@echo off
rem Framing You Editing Machine launcher on Windows (fyem on macOS):
rem   fyem steps ^| fyem new ^<project^> --source ^<video^> ^| fyem run ^<project^> ^| fyem onboard
setlocal
set "PYTHONUTF8=1"
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo The editor is not installed yet. Run:  powershell -ExecutionPolicy Bypass -File setup\install.ps1
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0engine\cli.py" %*
