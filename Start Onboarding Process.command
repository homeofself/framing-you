#!/bin/zsh
# Double-click in Finder: starts the onboarding and opens it in your browser.
# The first time it installs what the engine needs (10-20 minutes). Close this window (or press Ctrl+C) to stop;
# your answers are saved, and the next double-click continues where you left off.
cd "$(dirname "$0")"
clear
echo "Framing You Editing Machine: onboarding"
echo ""
if [[ ! -x .venv/bin/python ]]; then
  ./setup/homebrew.sh; r=$?
  if [[ $r == 3 ]]; then echo ""; read -k1 "?Press any key here when the Homebrew window says it is done (or to go on without it)."; echo ""; fi
  echo "First start: installing (10-20 minutes)..."
  ./setup/install.sh || { echo ""; echo "The install stopped. Read the message above, fix it, then double-click again."; read -k1 "?Press any key to close."; exit 1; }
  echo ""
fi
# first the files, one thing at a time; the page opens when they are in
if ! ./fyem materials; then
  echo ""; echo "Your folder is open. Add what is asked for above, then double-click this file again."
  read -k1 "?Press any key to close."; exit 0
fi
./fyem onboard
