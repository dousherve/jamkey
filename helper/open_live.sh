#!/bin/bash
# Opens Ableton Live. Chrome runs this for the extension, as a native messaging host: it's the only part of jamkey
# that works while Live is closed. Answers with the length of the JSON, then the JSON.
answer() { printf "\\x$(printf %02x ${#1})\\x00\\x00\\x00%s" "$1"; exit; }
app=$(cat "$(dirname "$0")/../live-app" 2>/dev/null)  # the one that last ran jamkey
[ -d "$app" ] || app=$(ls -dt /Applications/Ableton\ Live*.app "$HOME"/Applications/Ableton\ Live*.app 2>/dev/null | head -1)
[ -d "$app" ] || answer '{"opened":false}'
running=false
pgrep -f "Ableton Live.*/Contents/MacOS/Live" >/dev/null && running=true
"${JAMKEY_OPEN:-/usr/bin/open}" "$app" >/dev/null 2>&1 || answer '{"opened":false}'
answer "{\"opened\":true,\"running\":$running}"
