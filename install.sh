#!/bin/bash
# Installs jamkey for this user, or updates it. Needs no Homebrew, no password and no developer tools:
#   curl -fsSL https://jamkey.dousherve.fr/install.sh | bash
# Everything is in functions, and the last line starts it: if the download of this file is cut, nothing runs.
set -euo pipefail

usage() {
  cat <<END
Installs jamkey, or updates it:
  curl -fsSL https://jamkey.dousherve.fr/install.sh | bash

To add something, end the line with: | bash -s -- followed by
  --yes              ask nothing, and take the usual answers
  --template WHICH   the Live template to add: autotune, advanced, artist, yes (the best one for this Mac) or no
  --singers "A, B"   one or two names, for the template's tracks
  uninstall          remove jamkey. Your jams, beats, projects and templates stay
  --help             show this

JAMKEY_SOURCE is where to download jamkey from, instead of GitHub: the address of a .tar.gz, which can start with file://
END
}

fail() { printf '\n' >&2; printf '%s\n' "$@" >&2; exit 1; }

main() {
  local from=$1 all
  shift
  all=("$@")
  APP="$HOME/Library/Application Support/jamkey"
  HOST="$HOME/Library/Application Support/Google/Chrome/NativeMessagingHosts/com.jamkey.live.json"
  SOURCE=${JAMKEY_SOURCE:-https://github.com/dousherve/jamkey/archive/refs/heads/main.tar.gz}
  YES='' TEMPLATE='' SINGERS='' UNINSTALL='' TMP='' MAKING='' STAGED='' MADE='' NOTE='' N=0
  while [ $# -gt 0 ]; do
    case $1 in
      uninstall) UNINSTALL=yes ;;
      --yes) YES=yes ;;
      --template)
        TEMPLATE=${2:-}
        case $TEMPLATE in yes|no|autotune|advanced|artist) shift ;; *) fail "After --template, say yes, no, autotune, advanced or artist." ;; esac ;;
      --singers)
        SINGERS=${2:-}
        [ "$SINGERS" ] || fail "After --singers, give one or two names: --singers \"A, B\""
        shift ;;
      --help|-h) usage; exit ;;
      *) fail "The installer doesn't know \"$1\". This is what it knows:" "" "$(usage)" ;;
    esac
    shift
  done
  [ "$(uname)" = Darwin ] || fail "jamkey is for Macs."
  [ "$(id -u)" != 0 ] || fail "Run this again without sudo: jamkey is only for you, and needs no password."
  trap cleanup EXIT
  trap 'exit 130' INT TERM HUP
  unset PYTHONHOME PYTHONPATH
  if [ "$UNINSTALL" ]; then
    uninstall
  elif [ -f "$from" ] && [ -f "$(dirname "$from")/helper/server.py" ]; then
    cd "$(dirname "$from")"
    install
  else
    download ${all[@]+"${all[@]}"}
  fi
}

# shellcheck disable=SC2329  # main() traps it
cleanup() {
  local status=$?
  if [ "$TMP" ]; then rm -rf "${TMP:?}"; fi
  if [ "$MAKING" ]; then rm -rf "${MAKING:?}"; fi
  if [ "$STAGED" ]; then unstage; fi
  if [ "$status" != 0 ] && [ "$NOTE" ]; then printf '%s\n' "$NOTE" >&2; fi
}

unstage() { rm -rf "${APP:?}"/{venv,helper,extension,templates,transcribe}.new "${SCRIPTS:?}/jamkey.new"; }

# Piped: get the source, and let its own install.sh go on.
download() {
  TMP=$(mktemp -d)
  echo "Downloading jamkey."
  curl -fsSL -o "$TMP/jamkey.tar.gz" "$SOURCE" ||
    fail "jamkey couldn't be downloaded from $SOURCE" "Check that this Mac is online, then run the same command again. Nothing was changed."
  mkdir "$TMP/jamkey"
  if ! tar -xzf "$TMP/jamkey.tar.gz" -C "$TMP/jamkey" --strip-components 1 2>/dev/null || [ ! -f "$TMP/jamkey/helper/server.py" ]; then
    fail "What was downloaded from $SOURCE isn't jamkey, or is damaged." "Run the same command again. Nothing was changed."
  fi
  bash "$TMP/jamkey/install.sh" "$@"
}

recording() {
  local pid
  pid=$(sed -n 's/.*"pid": *\([0-9][0-9]*\).*/\1/p' "$APP/recording.json" 2>/dev/null) || return 1
  [ "$pid" ] && [[ "$(ps -o command= -p "$pid")" == *record.py* ]]
}

live_is_open() { pgrep -f "$APP/helper/server.py" >/dev/null; }

# Live's User Library: where the preferences of the Live that was used last say it is.
find_library() {
  local f last='' path
  LIBRARY="$HOME/Music/Ableton/User Library"
  for f in "$HOME/Library/Preferences/Ableton/Live "*/Library.cfg; do
    if [ "$f" -nt "$last" ]; then last=$f; fi
  done
  path=$(xmllint --xpath 'concat(//UserLibrary//ProjectPath/@Value, "/", //UserLibrary//ProjectName/@Value)' "$last" 2>/dev/null) || path=''
  if [ "${path%/*}" ] && [ "${path##*/}" ]; then LIBRARY=$path; fi
  SCRIPTS="$LIBRARY/Remote Scripts"
}

install() {
  local oldest build sum essentia packages env first='' new_script='' new_page='' f
  MACOS=$(sw_vers -productVersion)
  # Not uname: it says Intel on any Mac, in a Terminal that runs in Rosetta.
  if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ]; then
    INTEL='' oldest=15 build=cpython-3.14.11%2B20261215-aarch64 essentia=2.1b6.dev1438
    sum=31560ea435133f1f81691492e56a84471e618ce242a835eb87e24c79c57c993c
  else  # this essentia is the last one for macOS 13 and 14, and it stops at Python 3.13
    INTEL=yes oldest=13 build=cpython-3.13.18%2B20261215-x86_64 essentia=2.1b6.dev1389
    sum=f42a1c210e73a27dcbecb5bafc0ef6733b5d9f2606c73fc714ecef3e3428cfc0
  fi
  packages=("essentia==$essentia" numpy==2.5.5 sounddevice==0.5.6 cffi==2.1.1 pycparser==3.12 pyyaml==6.0.5 six==1.17.0)
  [ "${MACOS%%.*}" -ge $oldest ] || fail "Too old for jamkey: this Mac has macOS $MACOS, and it takes $oldest or later."
  ! recording || fail "A jam is being recorded. Stop it, then run this again."
  find_library
  [ -d "$LIBRARY" ] || [ "$LIBRARY" = "$HOME/Music/Ableton/User Library" ] ||
    fail "Live's User Library is in $LIBRARY, which isn't there now." "Connect its disk, or choose another folder in Live's settings, under Library. Then run this again."
  if [ -d "$APP/helper" ]; then
    NOTE="jamkey wasn't updated. The version you had is still there, and still works."
  else
    first=yes NOTE="jamkey wasn't installed."
  fi
  mkdir -p "$APP" "$SCRIPTS" "$(dirname "$HOST")"

  # Python and the packages, in a folder named after their versions: an update only downloads them if they changed,
  # and what runs meanwhile keeps its own. The helper removes the old one later (ytdlp.py).
  env="$APP/env-$(echo "$build ${packages[*]}" | shasum | cut -c1-8)"
  if [ ! -f "$env/ready" ]; then
    echo "Downloading Python, and what listens to the beats (about 55 MB)."
    MAKING=$env
    rm -rf "${env:?}"
    mkdir "$env"
    curl -fsSL -o "$env/python.tar.gz" "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/$build-apple-darwin-install_only_stripped.tar.gz" ||
      fail "Python couldn't be downloaded from github.com. Check that this Mac is online, then run this again."
    echo "$sum  $env/python.tar.gz" | shasum -a 256 -c - >/dev/null 2>&1 || fail "The download of Python is damaged. Run this again."
    tar -xzf "$env/python.tar.gz" -C "$env"
    rm "$env/python.tar.gz"
    "$env/python/bin/python3" -m venv "$env/venv"
    "$env/venv/bin/python" -m pip --isolated install -q --disable-pip-version-check --no-cache-dir --no-deps --only-binary :all: "${packages[@]}" ||
      fail "Some packages couldn't be downloaded from pypi.org. Check that this Mac is online, then run this again."
  fi
  # Better to know now than in the middle of a jam.
  if ! "$env/venv/bin/python" helper/analyze.py /System/Library/Sounds/Submarine.aiff >/dev/null || ! "$env/venv/bin/python" -c "import sounddevice"; then
    fail "What finds the key of a beat doesn't work on this Mac (macOS $MACOS)."
  fi
  touch "$env/ready"
  MAKING=''
  echo "Looking for yt-dlp, deno and ffmpeg. If Homebrew's aren't there or are old, jamkey gets its own (about 70 MB)."
  PATH=/usr/bin:/bin "$env/venv/bin/python" helper/ytdlp.py || fail "jamkey can't do without yt-dlp. Check that this Mac is online, then run this again."

  # Everything new is made ready beside the old, then takes its place at once.
  STAGED=yes
  unstage
  for f in helper extension templates; do
    [ ! -d $f ] || rsync -a --exclude __pycache__ $f/ "$APP/$f.new/"
  done
  rsync -a --exclude __pycache__ live/jamkey/ "$SCRIPTS/jamkey.new/"
  ln -s "${env##*/}/venv" "$APP/venv.new"
  lyrics
  ! recording || fail "A jam is being recorded. Stop it, then run this again: it will be quick."
  { same helper "$APP/helper" && same live/jamkey "$SCRIPTS/jamkey" && [ "$(readlink "$APP/venv")" = "${env##*/}/venv" ]; } || new_script=yes
  same extension "$APP/extension" || new_page=yes
  trap '' INT TERM HUP
  for f in venv helper extension templates transcribe; do swap "$APP/$f"; done
  swap "$SCRIPTS/jamkey"
  printf '%s\n' "$LIBRARY" >"$APP/user-library"
  # Lets the extension open Live.
  cat >"$HOST" <<END
{
  "name": "com.jamkey.live",
  "description": "Opens Ableton Live for jamkey",
  "path": "$APP/helper/open_live.sh",
  "type": "stdio",
  "allowed_origins": ["chrome-extension://hedlkmjefnlpbcenhdjpefafihchniic/"]
}
END
  trap 'exit 130' INT TERM HUP
  STAGED='' NOTE="jamkey is installed, but this wasn't finished. Run it again to see what's left to do."
  echo "Installed in $APP"
  add_template "$first"
  if [ -f "$APP/beats.json" ]; then after_update "$new_script" "$new_page"; else after_install; fi
}

same() { diff -rq -x __pycache__ -x .DS_Store "$1" "$2" >/dev/null 2>&1; }

swap() { # swap PLACE: what's in PLACE.new goes there. When there's nothing new, what was there goes away.
  rm -rf "${1:?}.old"
  if [ -e "$1" ] || [ -L "$1" ]; then mv "$1" "$1.old"; fi
  if [ -e "$1.new" ]; then mv "$1.new" "$1"; fi
  rm -rf "${1:?}.old"
}

# The tool that writes the lyrics. Without it, everything else works. Apple's transcriber needs macOS 26, and an Apple chip as far as we know.
lyrics() {
  if [ "$INTEL" ] || [ "${MACOS%%.*}" -lt 26 ]; then
    echo "No lyrics on this Mac: they need macOS 26 or later and an Apple chip. Everything else works."
  elif [ -x "$APP/transcribe" ] && same helper/transcribe.swift "$APP/helper/transcribe.swift"; then
    cp -p "$APP/transcribe" "$APP/transcribe.new"
  elif ! xcode-select -p >/dev/null 2>&1; then  # ask first: without the tools, macOS would open a window to install them
    echo "No lyrics for now: they need Apple's command line tools. Run xcode-select --install, then this again. Everything else works."
  elif ! xcrun swiftc -parse-as-library -O helper/transcribe.swift -o "$APP/transcribe.new" 2>/dev/null; then
    rm -f "$APP/transcribe.new"
    echo "No lyrics for now: Apple's command line tools on this Mac couldn't build what writes them. Update them in System Settings > General > Software Update, then run this again. Everything else works."
  fi
}

can_ask() { [ ! "$YES" ] && [ -t 1 ] && { : </dev/tty; } 2>/dev/null; }  # not on stdin: that's this script

ask() { # ask QUESTION DEFAULT: sets ANSWER. When there's nobody to answer, it's the default.
  ANSWER=''
  if can_ask; then
    printf '\n%s ' "$1"
    read -r ANSWER </dev/tty || echo
  fi
  ANSWER=${ANSWER:-$2}
}

# A Live template with AutoTune, the first time or when asked for. Whatever goes wrong here, jamkey is installed.
add_template() {
  local python="$APP/venv/bin/python" make="$APP/helper/newtemplate.py" found id name one two more names=() i=0
  [ -f "$make" ] && [ "$TEMPLATE" != no ] || return 0
  if [ ! "$TEMPLATE" ]; then
    [ "$1" ] || return 0
    if compgen -G "$LIBRARY/Templates/*.als" >/dev/null; then
      ask "You already have templates in Live. Add jamkey's too? [y/N]" n
    else
      ask "jamkey needs a Live set with AutoTune on the voice. Add a template that's ready? [Y/n]" y
    fi
    [[ "$ANSWER" == [yYoO]* ]] || return 0
  fi
  id=$TEMPLATE
  if [ ! "$id" ] || [ "$id" = yes ]; then
    found=$("$python" "$make" found) || found=''
    if [ ! "$found" ]; then
      echo "No template for now: there's no AutoTune on this Mac. Once it's installed, run this again with --template yes"
      return 0
    fi
    id=$(head -1 <<<"$found")
    if [ "$id" != "$found" ] && can_ask; then
      echo
      while read -r name; do
        i=$((i + 1))
        case $name in autotune) name=AutoTune ;; advanced) name="AutoTune Advanced" ;; artist) name="Auto-Tune Artist" ;; esac
        echo "$i. $name"
      done <<<"$found"
      ask "Which one do you use? [1]" 1
      if [[ "$ANSWER" == [1-9] ]] && [ "$ANSWER" -le $i ]; then id=$(sed -n "${ANSWER}p" <<<"$found"); fi
    fi
  fi
  if [ ! "$SINGERS" ]; then
    ask "Who sings? One or two names, with a comma between them. You can also just press Return:" ""
    SINGERS=$ANSWER
  fi
  IFS=, read -r one two more <<<"$SINGERS"
  for name in "$one" "$two"; do
    read -r name <<<"$name"  # without the spaces around it
    if [ "$name" ]; then names+=("$name"); fi
  done
  read -r more <<<"$more"
  if [ "$more" ]; then echo "The template has two voices at most. Without: $more"; fi
  if MADE=$("$python" "$make" make "$id" ${names[@]+"${names[@]}"}); then
    echo "Template: $MADE"
  else
    MADE=''
    echo "The template couldn't be made. Everything else is installed."
  fi
}

step() { # step TITLE LINE...
  N=$((N + 1))
  printf '\n%s. %s\n' $N "$1"
  shift
  [ $# = 0 ] || printf '   %s\n' "$@"
}

after_install() {
  local copied="Paste this path:"
  if [ -t 1 ] && printf %s "$APP/extension" | pbcopy 2>/dev/null; then copied="Press Cmd+V: this path is already copied."; fi
  printf '\nNow, what only you can do. With more details: https://jamkey.dousherve.fr/docs/install\n'
  step "In Ableton Live" \
    "Quit Live if it's open, then open it again." \
    "Open Settings > Tempo & MIDI. In a free Control Surface menu, choose jamkey. Leave Input and Output on None."
  if [ "$MADE" ]; then
    use_template
  else
    echo "   In your own set, AutoTune's panel in Live must show Key and Scale. Then save it as your default set."
  fi
  step "In Google Chrome" \
    "Open chrome://extensions and turn on Developer mode, at the top right." \
    "Click Load unpacked, then press Cmd+Shift+G. $copied" \
    "$APP/extension" \
    "Press Return, then click the button to select the folder."
  step "Play a type beat on YouTube, with a new set open in Live" "Its key shows under the title, and AutoTune follows."
}

use_template() {
  local name=${MADE##*/}
  echo "   Open Settings > Plug-Ins and turn on Use Audio Units v2: the template needs it."
  echo "   In Live's browser, click Templates, right-click \"${name%.als}\" and choose Set Default Live Set."
}

after_update() { # after_update NEW_SCRIPT NEW_EXTENSION
  printf '\nThis is jamkey %s. Your settings are as they were.\n' "$(sed -n 's/.*"version": "\(.*\)".*/\1/p' "$APP/extension/manifest.json")"
  if [ "$1" ] && live_is_open; then step "Quit Ableton Live and open it again" "It's still running the version before."; fi
  if [ "$2" ]; then step "In Chrome, open chrome://extensions and press the reload arrow on jamkey" "Then reload your YouTube tabs."; fi
  if [ "$MADE" ]; then
    step "To use the template, in Ableton Live"
    use_template
  fi
  [ $N != 0 ] || echo "There's nothing else to do."
}

uninstall() {
  local brew='' f
  ! recording || fail "A jam is being recorded. Stop it, then run this again."
  ! live_is_open || fail "Quit Ableton Live first, then run this again."
  find_library
  f=$(cat "$APP/user-library" 2>/dev/null) || f=''
  if [ -d "$APP/venv" ] && [ ! -e "$APP/venv/../yt-dlp" ] && [ ! -d "$APP/python" ]; then brew=yes; fi
  rm -rf "${SCRIPTS:?}/jamkey" "${HOST:?}"
  if [ "$f" ]; then rm -rf "${f:?}/Remote Scripts/jamkey"; fi
  # Only what jamkey put there, name by name.
  rm -rf "${APP:?}"/{env-*,python,python.new} "${APP:?}"/{venv,helper,extension,templates,transcribe}{,.new,.old} \
    "${APP:?}"/{settings,beats,phone,phone-list,downloads,recording}.{json,tmp} "${APP:?}"/{helper.log,live-app,user-library,.DS_Store}
  if [ -d "$APP" ] && ! rmdir "$APP" 2>/dev/null; then echo "Something else is in $APP, so that folder stays."; fi
  printf '\njamkey is removed, with its settings and the keys it remembered. What stays:\n'
  echo "- your jams, beats and projects, in $HOME/Music/jamkey or in the folders you chose"
  echo "- your Live templates, even jamkey's, in $LIBRARY/Templates"
  if [ "$brew" ]; then echo "- yt-dlp, deno and ffmpeg from Homebrew, which jamkey used"; fi
  printf '\nTo finish:\n'
  step "In Live, open Settings > Tempo & MIDI" "If a Control Surface menu still says jamkey, choose None."
  step "In Chrome, open chrome://extensions" "Click Remove on jamkey."
}

{ main "${BASH_SOURCE[0]:-}" "$@" </dev/null; exit; }
