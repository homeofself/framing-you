# Framing You Editing Machine: the install on Windows 10/11, 64-bit. Safe to run again.
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1 -What ro|en   what each program does, to say to the person; installs nothing
#   powershell -NoProfile -ExecutionPolicy Bypass -File setup\install.ps1 -Yes          installs, after they agreed. Without -Yes, a first install only asks (exit 3)
# It asks for no administrator rights and no "Yes" prompt: a program that is missing is downloaded into .tools\ in this folder
# (setup\tools.txt: fixed versions, checksums). Then it makes .venv; setup\install.py does the rest.
$ErrorActionPreference = "Continue"   # PowerShell 5.1 turns a native tool's stderr into a fatal error under Stop; every step checks its exit code instead
$ProgressPreference = "SilentlyContinue"      # the progress bar makes downloads many times slower in PowerShell 5.1
Set-Location (Split-Path -Parent $PSScriptRoot)
function Ok($m)   { Write-Host "OK  $m" -ForegroundColor Green }
function Warn($m) { Write-Host "!   $m" -ForegroundColor Yellow }
function Fail($m) { Write-Host "X   $m" -ForegroundColor Red; exit 1 }
function Run($what) { if ($LASTEXITCODE -ne 0) { Fail "$what failed (exit code $LASTEXITCODE). Read the lines above." } }
$root = (Get-Location).Path; $own = Join-Path $root ".tools"
# tools installed a moment ago are on the saved PATH, not yet on this window's PATH; the editor's own copies come first
$env:Path = "$own\bin;$own\node;$own\python;" + [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
$env:PYTHONUTF8 = "1"
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

if (-not [Environment]::Is64BitOperatingSystem) { Fail "This editor needs 64-bit Windows 10 or 11." }
if ($env:PROCESSOR_ARCHITECTURE -eq "ARM64") { Fail "Windows on ARM is not supported yet: the video libraries need an Intel or AMD processor." }
Ok "Windows 64-bit"
if ($root -match "OneDrive") { Warn "This folder is inside OneDrive, which breaks large videos. Move it to $HOME\FramingYou and run this again." }
elseif ($root.Length -gt 80) { Warn "This folder has a long path, and Windows stops at 260 characters. If a step fails on a file, move it to $HOME\FramingYou." }

# the space, before anything is downloaded (the numbers: setup\storage.txt)
function Gb($key) { $sum = 0.0; Get-Content setup\storage.txt | Where-Object { $_ -match "^$key\s" } | ForEach-Object { $sum += [double]::Parse(($_ -split "\s+")[1], [Globalization.CultureInfo]::InvariantCulture) }; return [int][Math]::Round($sum) }
$free = if ($env:FYEM_FREE_GB) { [int]$env:FYEM_FREE_GB } else { [int][Math]::Floor((Get-Item $root).PSDrive.Free / 1e9) }
$least = Gb "least"; $comfortable = Gb "comfortable"; $now = Gb "install"; $first = Gb "first"
Write-Host "Space on this disk: $free GB free. The editor takes about $($now + $first) GB ($now GB now, $first GB with your first clip), and a video up to $(Gb 'video') GB while it is being made."
if (Test-Path ".venv\Scripts\python.exe") { $least = 3 }                      # already installed: only what changed is downloaded
if ($free -lt $least) { Fail "Not enough space: this needs at least $least GB free, and $comfortable GB to be comfortable. Nothing was downloaded. Free some in Settings > System > Storage, then run this again." }
if ($free -ge $comfortable) { Ok "enough space" } else { Warn "It fits, but $comfortable GB free is comfortable: with less, a long video can run out of space." }
if ($args -contains "-Space") { exit 0 }                                      # only the check

function Python311 {
  if (Test-Path "$own\python\python.exe") { return "$own\python\python.exe" }
  if (Get-Command py -ErrorAction SilentlyContinue) { $p = & py -3.11 -c "import sys; print(sys.executable)" 2>$null; if ($LASTEXITCODE -eq 0 -and $p) { return "$p" } }
  return $null
}
function Have($name) {
  switch ($name) {
    "python"  { return [bool](Python311) }
    "node"    { $c = Get-Command node -ErrorAction SilentlyContinue; if (-not $c) { return $false }
                $v = [int](((& node --version) -replace "^v", "") -split "\.")[0]; return ($v -ge 20 -and [bool](Get-Command npx -ErrorAction SilentlyContinue)) }
    "ffmpeg"  { if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { return $false }; return [bool]((& ffmpeg -hide_banner -encoders 2>$null) -match "libx264") }
    "ffprobe" { return [bool](Get-Command ffprobe -ErrorAction SilentlyContinue) }
  }
}
# the first install starts only after the person knows what each program does and says yes (the words: setup\what.ro.txt, setup\what.en.txt)
if (($args -contains "-What") -or (($args -notcontains "-Yes") -and -not (Test-Path .venv))) {
  try { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false } catch { }
  $lang = "en"
  if ((Get-Culture).TwoLetterISOLanguageName -eq "ro") { $lang = "ro" }
  if ($args -contains "ro") { $lang = "ro" } elseif ($args -contains "en") { $lang = "en" }
  Write-Host "`nSAY THIS TO THE PERSON, then wait for their yes:`n"
  Get-Content "setup\what.$lang.txt" -Encoding UTF8 | Where-Object { $_ -notmatch "^(mac|ask)\|" } | ForEach-Object { Write-Host ($_.Replace("{now}", "$now").Replace("{later}", "$first")) }
  $here = @(); if (Have "python") { $here += "Python" }; if (Have "node") { $here += "Node.js" }; if ((Have "ffmpeg") -and (Have "ffprobe")) { $here += "ffmpeg" }
  if ($here.Count) { if ($lang -eq "ro") { Write-Host "Ai deja: $($here -join ', '). Pe acestea nu le mai instalez.`n" } else { Write-Host "You already have: $($here -join ', '). I won't install those again.`n" } }
  Get-Content "setup\what.$lang.txt" -Encoding UTF8 | Where-Object { $_ -match "^ask\|" } | ForEach-Object { Write-Host $_.Substring(4) }
  Write-Host "`nNOTHING IS INSTALLED YET. They said yes: run this again with -Yes"
  exit 3
}
function Get-Tool($name) {
  $row = Get-Content setup\tools.txt | Where-Object { $_ -match "^win\s+$name\s" } | Select-Object -First 1
  if (-not $row) { Fail "$name is not in setup\tools.txt" }
  $sha, $mb, $url = ($row -split "\s+")[2..4]
  New-Item -ItemType Directory -Force "$own\bin", "$own\download" | Out-Null
  $ext = if ($url -match "\.zip$") { ".zip" } elseif ($url -match "\.tar\.gz$") { ".tar.gz" } else { ".gz" }
  $f = "$own\download\$name$ext"
  Write-Host "Downloading $name (about $mb MB) ..."
  $done = $false
  foreach ($try in 1..4) { try { Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $f -ErrorAction Stop; $done = $true; break } catch { Start-Sleep -Seconds (2 * $try) } }
  if (-not $done) { Fail "Could not download $name. Check the internet connection and run this again." }
  if ((Get-FileHash $f -Algorithm SHA256).Hash.ToLower() -ne $sha) { Remove-Item $f; Fail "The download of $name is not the expected file, so it was deleted. Run this again; if it happens twice, tell whoever gave you the editor." }
  if ($ext -eq ".gz") {
    $in = [IO.File]::OpenRead($f); $gz = New-Object IO.Compression.GzipStream($in, [IO.Compression.CompressionMode]::Decompress); $out = [IO.File]::Create("$own\bin\$name.exe")
    $gz.CopyTo($out); $out.Close(); $gz.Close(); $in.Close()
  } else {
    if (Test-Path "$own\$name") { Remove-Item -Recurse -Force "$own\$name" }
    New-Item -ItemType Directory -Force "$own\$name" | Out-Null
    & "$env:SystemRoot\System32\tar.exe" -xf $f --strip-components 1 -C "$own\$name"; Run "Unpacking $name"      # Windows' own tar (also reads .zip)
  }
  Remove-Item $f
  if (-not (Have $name)) { Fail "$name was downloaded but does not start on this computer. Run .\fyem.cmd doctor, or tell whoever gave you the editor." }
}
foreach ($t in "python", "node", "ffmpeg", "ffprobe") {
  if (Have $t) { Ok $t } else { Get-Tool $t; Ok "$t (the editor's own copy)" }
}

$vpy = ".venv\Scripts\python.exe"
if (Test-Path .venv) { & $vpy -c "import pip" 2>$null; if (-not $? -or $LASTEXITCODE -ne 0) { Write-Host "Making the Python environment again (the old one no longer starts) ..."; Remove-Item -Recurse -Force .venv } }
if (-not (Test-Path $vpy)) { Write-Host "Creating .venv ..."; & (Python311) -m venv .venv; Run "Creating .venv" }
& $vpy setup\install.py; Run "The install"
