#!/bin/zsh
# Homebrew, the Mac's free "app store" for tools like ffmpeg, with its own official installer: a normal Mac window, no Terminal and no
# Apple developer tools. The person clicks and types their password there themselves; this script only downloads it, checks it and opens it.
#   ./setup/homebrew.sh --yes   after they agreed to the programs (./setup/install.sh --what)
#   exit 0: Homebrew is here (or this Mac can't have it) · exit 3: the window is open, run this again when they are done · exit 4: ask them first
set -e
cd "$(dirname "$0")/.."
BREW="${FYEM_BREW:-/opt/homebrew/bin/brew}"; LIST="${FYEM_TOOLS_LIST:-setup/tools.txt}"; OS="${FYEM_MACOS:-$(sw_vers -productVersion)}"
D="$PWD/.tools/download"; P="$D/Homebrew.pkg"
if [[ -x "$BREW" ]] && "$BREW" --version >/dev/null 2>&1; then
  rm -f "$P"; rmdir "$D" 2>/dev/null || true
  print "Homebrew is on this Mac. Next: ./setup/install.sh --yes"; exit 0
fi
if [[ "${OS%%.*}" -lt 15 ]]; then print "Homebrew needs macOS 15 or newer (this Mac has $OS). Nothing to do: ./setup/install.sh --yes brings its own copies of the tools."; exit 0; fi
if ! /usr/sbin/dseditgroup -o checkmember -m "$(id -un)" admin >/dev/null 2>&1 && [[ -z "$FYEM_MACOS" ]]; then
  print "This Mac account is not an administrator, so it can't install Homebrew. Nothing to do: ./setup/install.sh --yes brings its own copies of the tools."; exit 0
fi
if [[ "$1" != "--yes" ]]; then print "Nothing was opened: tell the person what will be installed and wait for their yes. The words:  ./setup/install.sh --what ro   (or en)"; exit 4; fi
read -r _ _ sha mb url <<< "$(awk '$1 == "mac" && $2 == "homebrew"' "$LIST")"
sum() { shasum -a 256 "$P" | cut -d' ' -f1; }
if [[ ! -f "$P" || "$(sum)" != "$sha" ]]; then
  mkdir -p "$D"; print "Downloading the Homebrew installer (about $mb MB) ..."
  curl --fail --location --silent --show-error --retry 4 --retry-delay 2 --connect-timeout 20 -o "$P" "$url" || { print "Could not download Homebrew. Skip it: ./setup/install.sh --yes works without it."; rm -f "$P"; exit 1; }
  [[ "$(sum)" == "$sha" ]] || { rm -f "$P"; print "The download of Homebrew is not the expected file, so it was deleted. Skip it: ./setup/install.sh --yes works without it."; exit 1; }
fi
${=FYEM_OPEN:-open} "$P"
cat <<'T'

WAITING FOR THE PERSON. The Homebrew installer is open on their screen. Tell them, in their language:
  1. A window called "Install Homebrew" is open. If you can't see it, look for its icon in the Dock.
  2. Click Continue, then Install. If it shows a licence, read it and click Agree if you accept it.
  3. A small window asks for your password: it is the one you unlock this Mac with (or use Touch ID). You type it there, never here.
  4. When it says the installation was successful, click Close and tell me "done".
Then run ./setup/homebrew.sh --yes again. They'd rather not, or it fails twice: go on with ./setup/install.sh --yes, which works without it.
T
exit 3
