#!/bin/zsh
# Framing You Editing Machine: one-time install (macOS, Apple Silicon). Safe to run again.
#   ./setup/install.sh
# Checks the tools, builds .venv from setup/requirements.lock.txt, prefetches the Node side (HyperFrames, pinned) and runs the self-checks.
set -e
cd "$(dirname "$0")/.."
ok()   { print -P "%F{green}✓%f $1"; }
fail() { print -P "%F{red}✗%f $1"; exit 1; }

[[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]] || fail "This engine needs a Mac with Apple Silicon (M1 or newer)."
ok "Mac with Apple Silicon"
command -v ffmpeg >/dev/null  || fail "ffmpeg is missing. Install it with:  brew install ffmpeg"
ok "ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}')"
PY=$(command -v python3.11 || true); [[ -n "$PY" ]] || fail "Python 3.11 is missing. Install it with:  brew install python@3.11"
ok "$($PY --version)"
command -v node >/dev/null || fail "Node 20 or newer is missing. Install it with:  brew install node"
NODE_MAJOR=$(node --version | sed 's/v\([0-9]*\).*/\1/'); [[ "$NODE_MAJOR" -ge 20 ]] || fail "Node $NODE_MAJOR is too old; need 20 or newer (brew upgrade node)."
ok "node $(node --version)"

if [[ ! -x .venv/bin/python ]]; then print "Creating .venv ..."; $PY -m venv .venv; fi
print "Installing the Python packages (a few minutes the first time) ..."
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r setup/requirements.lock.txt
ok "Python packages"
.venv/bin/python -m pip install --quiet --upgrade yt-dlp      # reference videos: always the newest (the sites change often), not pinned
ok "yt-dlp $(.venv/bin/yt-dlp --version)"

print "Fetching HyperFrames (pinned in the engine) ..."
npx --yes hyperframes@0.9.10 --version >/dev/null 2>&1 || fail "Could not fetch HyperFrames (needs internet the first time)."
ok "HyperFrames 0.9.10"

chmod +x fyem
.venv/bin/python setup/test_onboard.py >/dev/null && ok "onboarding self-check"
.venv/bin/python setup/test_rhythm.py >/dev/null && ok "rhythm self-check"
print ""
print "Installed. Next:  ./fyem onboard      (about 30 minutes, once: sets your style)"
print "The first transcription downloads the Whisper model (about 3 GB), the first cutout downloads the background-removal model."
