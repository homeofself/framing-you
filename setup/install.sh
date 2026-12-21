#!/bin/zsh
# Framing You Editing Machine: one-time install (macOS, Apple Silicon). Safe to run again.
#   ./setup/install.sh
# Checks the tools and makes .venv; setup/install.py does the rest (packages from the lock file, HyperFrames, self-checks).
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
chmod +x fyem
.venv/bin/python setup/install.py
