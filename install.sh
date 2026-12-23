#!/bin/bash
# Installs jamkey for this user. Safe to run again to update.
set -euo pipefail
cd "$(dirname "$0")"
APP="$HOME/Library/Application Support/jamkey"
SCRIPTS="$HOME/Music/Ableton/User Library/Remote Scripts"
for t in yt-dlp ffmpeg python3.14; do command -v $t >/dev/null || { echo "Missing $t: brew install yt-dlp ffmpeg python@3.14"; exit 1; }; done
mkdir -p "$APP" "$SCRIPTS"
rsync -a --delete --exclude __pycache__ helper extension "$APP/"
rsync -a --delete --exclude __pycache__ live/jamkey "$SCRIPTS/"
[ -x "$APP/venv/bin/python" ] || python3.14 -m venv "$APP/venv"
"$APP/venv/bin/pip" -q install --disable-pip-version-check "essentia==2.1b6.dev1438" "numpy" "sounddevice==0.5.6" || { echo "pip failed"; exit 1; }
# Writes the lyrics. It takes macOS 26 and Apple's command line tools; without them, everything else works.
if ! xcrun swiftc -parse-as-library -O helper/transcribe.swift -o "$APP/transcribe" 2>/dev/null; then
  rm -f "$APP/transcribe"
  echo "No lyrics: they need macOS 26 and the command line tools (xcode-select --install)"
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
