#!/bin/zsh
# Framing You Editing Machine: the install (macOS 14 or newer, Apple Silicon). Safe to run again.
#   ./setup/install.sh --what ro|en   what will be installed and what each program does, to say to the person; installs nothing
#   ./setup/install.sh --yes          installs, after they agreed. Without --yes, a first install only asks (exit 3)
#   ./setup/install.sh --space        only says how much space it needs and how much is free
# It never asks for a password. A program that is missing comes from Homebrew when this Mac has it (setup/homebrew.sh, the step before);
# without Homebrew, or when that fails, it is downloaded into .tools/ in this folder (setup/tools.txt: fixed versions, checksums).
# Then it makes .venv; setup/install.py does the rest.
set -e
cd "$(dirname "$0")/.."
ok()   { print -P "%F{green}✓%f $1"; }
fail() { print -P "%F{red}✗%f $1"; exit 1; }
LIST="${FYEM_TOOLS_LIST:-setup/tools.txt}"                      # another list: setup/test_install.py
OWN="$PWD/.tools"
BREW="${FYEM_BREW:-/opt/homebrew/bin/brew}"
export PATH="$OWN/bin:$OWN/node/bin:$OWN/python/bin:$PATH:${BREW:h}"        # Homebrew is not on the PATH of every terminal

[[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]] || fail "This editor needs a Mac with Apple Silicon (M1 or newer)."
[[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ]] || fail "This editor needs macOS 14 or newer; this Mac has $(sw_vers -productVersion). Update it in System Settings > General > Software Update, then run this again."
ok "Mac with Apple Silicon, macOS $(sw_vers -productVersion)"

# the space, before anything is downloaded (the numbers: setup/storage.txt)
gb() { awk -v k="$1" '$1 == k { s += $2 } END { printf "%.0f", s }' setup/storage.txt }
free="${FYEM_FREE_GB:-$(df -k "$PWD" | awk 'NR == 2 { printf "%.0f", $4 / 1000000 }')}"
installs=$(gb install); first=$(gb first); least=$(gb least); comfortable=$(gb comfortable)
print "Space on this disk: $free GB free. The editor takes about $((installs + first)) GB ($installs GB now, $first GB with your first clip), and a video up to $(gb video) GB while it is being made."
[[ -x .venv/bin/python ]] && least=3                                        # already installed: only what changed is downloaded
[[ $free -ge $least ]] || fail "Not enough space: this needs at least $least GB free, and $comfortable GB to be comfortable. Nothing was downloaded. Free some in System Settings > General > Storage, then run this again."
[[ $free -ge $comfortable ]] && ok "enough space" || print -P "%F{yellow}!%f It fits, but $comfortable GB free is comfortable: with less, a long video can run out of space."
[[ "$1" == "--space" ]] && exit 0                                           # only the check

# is the program here, and good enough? (python3 and git from Apple are never tried: without the developer tools they open an Apple window)
have() {
  local p; p=$(whence -p $2 2>/dev/null) || return 1
  [[ -n "$FYEM_OWN_TOOLS" && "$p" != "$OWN"/* ]] && return 1          # FYEM_OWN_TOOLS=1: only the editor's own copies
  case $1 in
    python)  "$p" -c "import sys, venv; sys.exit(sys.version_info[:2] != (3, 11))" >/dev/null 2>&1 ;;
    node)    [[ "$("$p" --version 2>/dev/null | sed 's/v\([0-9]*\).*/\1/')" -ge 20 ]] && whence -p npx >/dev/null ;;
    ffmpeg)  "$p" -hide_banner -encoders 2>/dev/null | grep -q libx264 ;;
    ffprobe) "$p" -version >/dev/null 2>&1 ;;
  esac
}
# the first install starts only after the person knows what each program does and says yes (the words: setup/what.ro.txt, setup/what.en.txt)
if [[ "$1" == "--what" || ( "$1" != "--yes" && ! -d .venv ) ]]; then
  lang="${2:l}"; [[ -n "$lang" ]] || { [[ "$(defaults read -g AppleLocale 2>/dev/null)" == ro* ]] && lang=ro || lang=en }
  [[ -f "setup/what.$lang.txt" ]] || lang=en
  print "\nSAY THIS TO THE PERSON, then wait for their yes:\n"
  sed -e '/^ask|/d' -e 's/^mac|//' -e "s/{now}/$installs/" -e "s/{later}/$first/" "setup/what.$lang.txt"
  here=(); [[ -x "$BREW" ]] && here+=Homebrew
  have python python3.11 && here+=Python; have node node && here+=Node.js; have ffmpeg ffmpeg && have ffprobe ffprobe && here+=ffmpeg
  [[ ${#here} -gt 0 ]] && { [[ $lang == ro ]] && print "Ai deja: ${(j:, :)here}. Pe acestea nu le mai instalez.\n" || print "You already have: ${(j:, :)here}. I won't install those again.\n" }
  sed -n 's/^ask|//p' "setup/what.$lang.txt"
  print "\nNOTHING IS INSTALLED YET. They said yes:  ./setup/homebrew.sh --yes  and then  ./setup/install.sh --yes"
  exit 3
fi
get() {
  local name=$1 row sha mb url f
  row=$(awk -v n="$name" '$1 == "mac" && $2 == n' "$LIST"); [[ -n "$row" ]] || fail "$name is not in $LIST"
  read -r _ _ sha mb url <<< "$row"
  mkdir -p "$OWN/bin" "$OWN/download"; f="$OWN/download/$name"
  print "Downloading $name (about $mb MB) ..."
  curl --fail --location --silent --show-error --retry 4 --retry-delay 2 --connect-timeout 20 -o "$f" "$url" || fail "Could not download $name. Check the internet connection and run this again."
  if [[ "$(shasum -a 256 "$f" | cut -d' ' -f1)" != "$sha" ]]; then rm -f "$f"; fail "The download of $name is not the expected file, so it was deleted. Run this again; if it happens twice, tell whoever gave you the editor."; fi
  case $name in
    ffmpeg|ffprobe) gunzip -c < "$f" > "$OWN/bin/$name"; chmod +x "$OWN/bin/$name" ;;
    *) rm -rf "$OWN/$name"; mkdir -p "$OWN/$name"; tar -xzf "$f" --strip-components 1 -C "$OWN/$name" ;;
  esac
  rm -f "$f"; rehash
  have $name $2 || fail "$name was downloaded but does not start on this Mac. Run ./fyem doctor, or tell whoever gave you the editor."
}
# from Homebrew, when it is here; anything that goes wrong is not the person's problem: the editor's own copy is next
from_brew() {
  [[ -x "$BREW" && -z "$FYEM_OWN_TOOLS" ]] || return 1
  local f=$1; [[ $1 == python ]] && f=python@3.11; [[ $1 == ffprobe ]] && f=ffmpeg
  print "Installing $f with Homebrew ..."
  NONINTERACTIVE=1 HOMEBREW_NO_ENV_HINTS=1 "$BREW" install --quiet $f </dev/null >/dev/null 2>&1 || { print "Homebrew could not install $f; using the editor's own copy."; return 1; }
  rehash; have $1 $2
}
for t in "python python3.11" "node node" "ffmpeg ffmpeg" "ffprobe ffprobe"; do
  name=${t%% *}; cmd=${t##* }
  have $name $cmd || from_brew $name $cmd || get $name $cmd
  [[ "$(whence -p $cmd)" == "$OWN"/* ]] && ok "$name (the editor's own copy)" || ok "$name (already on this Mac)"
done
[[ -d "$OWN/download" ]] && rmdir "$OWN/download" 2>/dev/null || true

# the Python environment; a moved folder or a removed Python breaks it, so it is made again then
if [[ -d .venv ]] && ! .venv/bin/python -c "import pip" >/dev/null 2>&1; then print "Making the Python environment again (the old one no longer starts) ..."; rm -rf .venv; fi
if [[ ! -x .venv/bin/python ]]; then print "Creating .venv ..."; "$(whence -p python3.11)" -m venv .venv; fi
chmod +x fyem
[[ -n "$FYEM_TOOLS_ONLY" ]] && exit 0
.venv/bin/python setup/install.py
