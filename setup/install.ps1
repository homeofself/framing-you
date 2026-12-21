# Framing You Editing Machine: one-time install on Windows 10/11, 64-bit. Safe to run again.
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1
# Checks the tools, builds .venv from setup\requirements.lock.txt, prefetches the Node side (HyperFrames, pinned) and runs the
# self-checks. The four tools it needs are installed by the creator with one winget line (printed below when one is missing):
# winget asks them to accept the licence terms and Windows asks them to click Yes, so an assistant never does it for them.
$ErrorActionPreference = "Continue"   # PowerShell 5.1 turns a native tool's stderr into a fatal error under Stop; every step checks its exit code instead
Set-Location (Split-Path -Parent $PSScriptRoot)
function Ok($m)   { Write-Host "OK  $m" -ForegroundColor Green }
function Warn($m) { Write-Host "!   $m" -ForegroundColor Yellow }
function Fail($m) { Write-Host "X   $m" -ForegroundColor Red; exit 1 }
function Run($what) { if ($LASTEXITCODE -ne 0) { Fail "$what failed (exit code $LASTEXITCODE). Read the lines above." } }
# tools installed a moment ago are on the saved PATH, not yet on this window's PATH
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
$env:PYTHONUTF8 = "1"

if (-not [Environment]::Is64BitOperatingSystem) { Fail "This engine needs 64-bit Windows 10 or 11." }
if ($env:PROCESSOR_ARCHITECTURE -eq "ARM64") { Fail "Windows on ARM is not supported yet: the video libraries need an Intel or AMD processor." }
Ok "Windows 64-bit"
if ((Get-Location).Path -match "OneDrive") { Warn "This folder is inside OneDrive, which breaks large videos. Move it to $HOME\FramingYou and run this again." }

$line = "winget install -e --id Python.Python.3.11; winget install -e --id OpenJS.NodeJS.LTS; winget install -e --id Gyan.FFmpeg; winget install -e --id Git.Git"
$missing = @()
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { $missing += "ffmpeg" }
$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { $missing += "Python 3.11" } else { & py -3.11 -c "import sys" 2>$null; if ($LASTEXITCODE -ne 0) { $missing += "Python 3.11" } }
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { $missing += "Node" }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { $missing += "Git" }
if ($missing.Count -gt 0) {
  Write-Host ""
  Write-Host "Missing: $($missing -join ', '). Open PowerShell (Start menu, type PowerShell, press Enter), paste this line, press Enter,"
  Write-Host "answer Y to the licence questions and click Yes when Windows asks. Then run this installer again:"
  Write-Host ""
  Write-Host "  $line" -ForegroundColor Cyan
  Write-Host ""
  exit 1
}
Ok ("ffmpeg " + ((& ffmpeg -version | Select-Object -First 1) -split " ")[2])
Ok (& py -3.11 --version)
$nodeMajor = [int](((& node --version) -replace "^v", "") -split "\.")[0]
if ($nodeMajor -lt 20) { Fail "Node $nodeMajor is too old; need 20 or newer: winget upgrade -e --id OpenJS.NodeJS.LTS" }
Ok ("node " + (& node --version))

$vpy = ".venv\Scripts\python.exe"
if (-not (Test-Path $vpy)) { Write-Host "Creating .venv ..."; & py -3.11 -m venv .venv; Run "Creating .venv" }
Write-Host "Installing the Python packages (several minutes the first time) ..."
& $vpy -m pip install --quiet --upgrade pip; Run "Updating pip"
& $vpy -m pip install --quiet -r setup\requirements.lock.txt; Run "Installing the Python packages"
Ok "Python packages"
& $vpy -m pip install --quiet --upgrade yt-dlp; Run "Installing yt-dlp"     # reference videos: always the newest (the sites change often), not pinned
Ok ("yt-dlp " + (& .venv\Scripts\yt-dlp.exe --version))

Write-Host "Fetching HyperFrames (pinned in the engine) ..."
& npx --yes hyperframes@0.9.10 --version *> $null
if ($LASTEXITCODE -ne 0) { Fail "Could not fetch HyperFrames (needs internet the first time)." }
Ok "HyperFrames 0.9.10"

& $vpy setup\test_onboard.py | Out-Null; Run "The onboarding self-check"; Ok "onboarding self-check"
& $vpy setup\test_rhythm.py | Out-Null; Run "The rhythm self-check"; Ok "rhythm self-check"
Write-Host ""
Write-Host "Installed. Next:  .\fyem.cmd onboard      (about 30 minutes, once: sets your style)"
Write-Host "The first transcription downloads the speech model (about 3 GB), the first cutout downloads the background-removal model."
Write-Host "Without an NVIDIA graphics card both run on the processor: it works, only slower."
