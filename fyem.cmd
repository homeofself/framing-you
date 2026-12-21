@echo off
rem Framing You Editing Machine launcher on Windows (fyem on macOS):
rem   fyem steps ^| fyem new ^<project^> --source ^<video^> ^| fyem run ^<project^> ^| fyem onboard
setlocal
set "PYTHONUTF8=1"
rem tools installed after this window opened (ffmpeg, node, git) are on the saved PATH only: add it, keep this window's own
set "FYEM_OLDPATH=%PATH%"
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%P;%FYEM_OLDPATH%"
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo The editor is not installed yet. Run:  powershell -ExecutionPolicy Bypass -File setup\install.ps1
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0engine\cli.py" %*
