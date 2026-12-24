#!/bin/bash
# Installs jamkey for this user. Safe to run again to update.
set -euo pipefail
cd "$(dirname "$0")"
APP="$HOME/Library/Application Support/jamkey"
SCRIPTS="$HOME/Music/Ableton/User Library/Remote Scripts"
VERSION=$(sw_vers -productVersion) MACOS=${VERSION%%.*}
# Not uname: it says Intel on any Mac, in a Terminal that runs in Rosetta.
if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ]; then INTEL='' OLDEST=15; else INTEL=yes OLDEST=13; fi
[ "$MACOS" -ge $OLDEST ] || { echo "Too old for jamkey: this Mac has macOS $VERSION, and it takes $OLDEST or later."; exit 1; }
if [ ! "$INTEL" ]; then
  for t in yt-dlp ffmpeg python3.14; do command -v $t >/dev/null || { echo "Missing $t: brew install yt-dlp ffmpeg python@3.14"; exit 1; }; done
fi
mkdir -p "$APP" "$SCRIPTS"
rsync -a --delete --exclude __pycache__ helper extension "$APP/"
rsync -a --delete --exclude __pycache__ live/jamkey "$SCRIPTS/"
PYTHON=python3.14 PACKAGES=("essentia==2.1b6.dev1438")
if [ "$INTEL" ]; then
  # Homebrew has no ready-made packages for Intel any more: Python comes from the builds that uv uses, and the rest from pip.
  # This essentia is the last one for macOS 13 and 14, and it stops at Python 3.13. Running this again also updates yt-dlp.
  PYTHON="$APP/python/bin/python3.13" PACKAGES=(--upgrade --only-binary :all: "essentia==2.1b6.dev1389" "yt-dlp[default,deno]" imageio-ffmpeg)
  echo "Downloading what jamkey needs. It takes a few minutes the first time."
  if [ ! -x "$PYTHON" ]; then
    NEW="$APP/python.new"
    rm -rf "$NEW" "$APP/python" && mkdir "$NEW"
    curl -fL --progress-bar -o "$NEW/python.tar.gz" https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-x86_64-apple-darwin-install_only_stripped.tar.gz
    echo "f42a1c210e73a27dcbecb5bafc0ef6733b5d9f2606c73fc714ecef3e3428cfc0  $NEW/python.tar.gz" | shasum -a 256 -c - >/dev/null
    tar -xzf "$NEW/python.tar.gz" -C "$NEW"
    mv "$NEW/python" "$APP/python"
    rm -rf "$NEW"
  fi
fi
[ -x "$APP/venv/bin/python" ] || "$PYTHON" -m venv "$APP/venv"
"$APP/venv/bin/pip" -q install --disable-pip-version-check "${PACKAGES[@]}" "numpy" "sounddevice==0.5.6" || { echo "pip failed"; exit 1; }
if [ "$INTEL" ]; then
  ln -sf "$("$APP/venv/bin/python" -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())")" "$APP/venv/bin/ffmpeg"
  # Better to know now than in the middle of a jam.
  for t in "yt-dlp --version" "deno --version" "ffmpeg -version" "python helper/analyze.py /System/Library/Sounds/Submarine.aiff"; do
    "$APP/venv/bin/"$t >/dev/null || { echo "This doesn't work on this Mac: $t"; exit 1; }
  done
fi
# Writes the lyrics. Without it, everything else works. Apple's transcriber needs macOS 26, and an Apple chip as far as we know.
if [ "$INTEL" ] || [ "$MACOS" -lt 26 ]; then
  rm -f "$APP/transcribe"
  echo "No lyrics on this Mac: they need macOS 26 or later and an Apple chip. Everything else works."
elif ! xcrun swiftc -parse-as-library -O helper/transcribe.swift -o "$APP/transcribe" 2>/dev/null; then
  rm -f "$APP/transcribe"
  echo "No lyrics for now: they need Apple's command line tools. Run xcode-select --install, then this again. Everything else works."
fi
# Lets the extension open Live.
HOSTS="$HOME/Library/Application Support/Google/Chrome/NativeMessagingHosts"
mkdir -p "$HOSTS"
cat > "$HOSTS/com.jamkey.live.json" <<END
{
  "name": "com.jamkey.live",
  "description": "Opens Ableton Live for jamkey",
  "path": "$APP/helper/open_live.sh",
  "type": "stdio",
  "allowed_origins": ["chrome-extension://hedlkmjefnlpbcenhdjpefafihchniic/"]
}
END
"$APP/venv/bin/python" -c "import essentia.standard, sounddevice"
echo "Installed in $APP"
