#!/bin/zsh
# Double-click in Finder: starts the onboarding and opens it in your browser.
# The first time it installs what the engine needs (a few minutes). Close this window (or press Ctrl+C) to stop;
# your answers are saved, and the next double-click continues where you left off.
cd "$(dirname "$0")"
clear
echo "Framing You Editing Machine: onboarding"
echo ""
if [[ ! -x .venv/bin/python ]]; then
  echo "First start: installing (a few minutes)..."
  ./setup/install.sh || { echo ""; echo "The install stopped. Read the message above, fix it, then double-click again."; read -k1 "?Press any key to close."; exit 1; }
  echo ""
fi
./fyem onboard
