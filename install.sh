#!/bin/bash
# Installs jamkey for this user, or updates it. Needs no Homebrew, no password and no developer tools:
#   curl -fsSL https://jamkey.dousherve.fr/install.sh | bash
# Everything is in functions, and the last line starts it: if the download of this file is cut, nothing runs.
set -euo pipefail

# Everything it says is written twice: say ENGLISH FRENCH. French if it's the Mac's first language, English everywhere else.
say() { if [ "$FRENCH" ]; then printf '%s\n' "$2"; else printf '%s\n' "$1"; fi; }
fail() { { echo; say "$@"; } >&2; exit 1; }
get() { curl -fsSL --connect-timeout 20 --speed-limit 1000 --speed-time 30 -o "$1" "$2"; }  # get FILE URL
intact() { echo "$2  $1" | shasum -a 256 -c - >/dev/null 2>&1; }  # intact FILE SHA256

# limit SECONDS COMMAND: stops it when it takes longer than that, rather than wait forever.
limit() {
  local status=0
  # shellcheck disable=SC2016  # these are Perl's
  perl -e '$t = shift; $p = fork; if (!$p) { exec @ARGV; exit 127 } $SIG{ALRM} = sub { kill 9, $p; $late = 1 }; alarm $t; waitpid $p, 0; exit($late ? 124 : $? ? 1 : 0)' "$@" || status=$?
  [ $status != 124 ] || say "No answer after $1 seconds." "Pas de réponse après $1 secondes." >&2
  return $status
}

language() { case $1 in fr*) FRENCH=yes ;; *) FRENCH='' ;; esac; }

usage() {
  say 'Installs jamkey, or updates it:
  curl -fsSL https://jamkey.dousherve.fr/install.sh | bash

To add something, end the line with: | bash -s -- followed by
  --yes              ask nothing, and take the usual answers
  --template WHICH   the Live template to add: autotune, advanced, artist, yes (the best one for this Mac) or no
  --singers "A, B"   one or two names, for the template'\''s tracks
  --lang en|fr       the language to speak, instead of the Mac'\''s
  uninstall          remove jamkey. Your jams, beats, projects and templates stay
  --help             show this

JAMKEY_SOURCE is where to download jamkey from, instead of GitHub: the address of a .tar.gz, which can start with file://' \
    'Installe jamkey, ou le met à jour :
  curl -fsSL https://jamkey.dousherve.fr/install.sh | bash

Pour ajouter quelque chose, termine la ligne par : | bash -s -- suivi de
  --yes              ne rien demander, et prendre les réponses habituelles
  --template LEQUEL  le template Live à ajouter : autotune, advanced, artist, yes (le meilleur pour ce Mac) ou no (aucun)
  --singers "A, B"   un ou deux noms, pour les pistes du template
  --lang en|fr       la langue à parler, au lieu de celle du Mac
  uninstall          désinstaller jamkey. Tes jams, tes prods, tes projets et tes templates restent
  --help             afficher ceci

JAMKEY_SOURCE dit d'\''où télécharger jamkey, au lieu de GitHub : l'\''adresse d'\''un .tar.gz, qui peut commencer par file://'
}

main() {
  local from=$1 all
  shift
  all=("$@")
  APP="$HOME/Library/Application Support/jamkey"
  HOST="$HOME/Library/Application Support/Google/Chrome/NativeMessagingHosts/com.jamkey.live.json"
  SOURCE=${JAMKEY_SOURCE:-https://github.com/dousherve/jamkey/archive/refs/heads/main.tar.gz}
  YES='' TEMPLATE='' SINGERS='' UNINSTALL='' TMP='' MAKING='' STAGED='' MADE='' NOTE='' N=0
  language "${JAMKEY_LANGUAGE:-$(defaults read -g AppleLanguages 2>/dev/null | sed -n '2s/[" ]//gp')}"
  while [ $# -gt 0 ]; do
    case $1 in
      uninstall) UNINSTALL=yes ;;
      --yes) YES=yes ;;
      --template)
        TEMPLATE=${2:-}
        case $TEMPLATE in
          yes|no|autotune|advanced|artist) shift ;;
          *) fail "After --template, say yes, no, autotune, advanced or artist." "Après --template, mets yes, no, autotune, advanced ou artist." ;;
        esac ;;
      --singers)
        SINGERS=${2:-}
        [ "$SINGERS" ] || fail "After --singers, give one or two names: --singers \"A, B\"" "Après --singers, donne un ou deux noms : --singers \"A, B\""
        shift ;;
      --lang)
        case ${2:-} in en|fr) language "$2" ;; *) fail "After --lang, say en or fr." "Après --lang, mets en ou fr." ;; esac
        shift ;;
      --help|-h) usage; exit ;;
      *) fail "The installer doesn't know \"$1\". To see what it knows, use --help" "L'installation ne connaît pas \"$1\". Pour voir ce qu'elle connaît, mets --help" ;;
    esac
    shift
  done
  [ "$(uname)" = Darwin ] || fail "jamkey is for Macs." "jamkey ne marche que sur Mac."
  [ "$(id -u)" != 0 ] || fail "Run this again without sudo: jamkey is only for you, and needs no password." "Relance sans sudo : jamkey n'est que pour toi, et n'a pas besoin de mot de passe."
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
  say "Downloading jamkey." "Téléchargement de jamkey."
  get "$TMP/jamkey.tar.gz" "$SOURCE" ||
    fail "jamkey couldn't be downloaded from $SOURCE
Check that this Mac is online, then run the same command again. Nothing was changed." \
      "Impossible de télécharger jamkey depuis $SOURCE
Vérifie que ce Mac est connecté à Internet, puis relance la même commande. Rien n'a changé."
  mkdir "$TMP/jamkey"
  if ! tar -xzf "$TMP/jamkey.tar.gz" -C "$TMP/jamkey" --strip-components 1 2>/dev/null || [ ! -f "$TMP/jamkey/helper/server.py" ]; then
    fail "What was downloaded from $SOURCE isn't jamkey, or is damaged.
Run the same command again. Nothing was changed." \
      "Ce qui a été téléchargé depuis $SOURCE n'est pas jamkey, ou est abîmé.
Relance la même commande. Rien n'a changé."
  fi
  bash "$TMP/jamkey/install.sh" "$@"
}

recording() {
  local pid
  pid=$(sed -n 's/.*"pid": *\([0-9][0-9]*\).*/\1/p' "$APP/recording.json" 2>/dev/null) || return 1
  [ "$pid" ] && [[ "$(ps -o command= -p "$pid")" == *record.py* ]]
}

not_during_a_jam() { ! recording || fail "A jam is being recorded. Stop it, then run this again." "Une jam est en cours d'enregistrement. Arrête-la, puis relance."; }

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
  local oldest python build sum essentia numpy sdl packages env first='' new_script='' new_page='' f
  local online="Check that this Mac is online, then run this again." en_ligne="Vérifie que ce Mac est connecté à Internet, puis relance."
  MACOS=$(sw_vers -productVersion)
  # Not uname: it says Intel on any Mac, in a Terminal that runs in Rosetta.
  if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ]; then INTEL='' oldest=15; else INTEL=yes oldest=12; fi
  essentia=2.1b6.dev1438 numpy=2.5.5 python=3.14.11 sdl=''
  if [ ! "$INTEL" ]; then
    python+=%2B20261215-aarch64 sum=31560ea435133f1f81691492e56a84471e618ce242a835eb87e24c79c57c993c
  elif [ "${MACOS%%.*}" -ge 15 ] && [ ! "${JAMKEY_OLD_MAC:-}" ]; then  # the tests try the older one on a newer Mac
    python+=%2B20261215-x86_64 sum=9e108fdb39f20ebcd1e618c3ece8d34e9b98731429e5f81729c867e94604b191
  else  # The last essentia for macOS 12, and its Python. It lacks SDL2: without it, macOS shows an alert and everything waits.
    essentia=2.1b6.dev1110 numpy=1.26.4 sdl=pysdl2_dll-2.32.10-py2.py3-none-macosx_10_11_x86_64.whl
    python=3.11.18%2B20261215-x86_64 sum=56b1ed9e7e9a6b70e827026058a0fdba5bbaab843df22d0da376a05a99feea15
  fi
  build=cpython-$python
  packages=("essentia==$essentia" "numpy==$numpy" sounddevice==0.5.6 cffi==2.1.1 pycparser==3.12 pyyaml==6.0.5 six==1.17.0)
  [ "${MACOS%%.*}" -ge $oldest ] || fail "Too old for jamkey: this Mac has macOS $MACOS, and it takes $oldest or later." "Trop ancien pour jamkey : ce Mac a macOS $MACOS, et il faut au moins macOS $oldest."
  not_during_a_jam
  find_library
  [ -d "$LIBRARY" ] || [ "$LIBRARY" = "$HOME/Music/Ableton/User Library" ] ||
    fail "Live's User Library is in $LIBRARY, which isn't there now.
Connect its disk, or choose another folder in Live's settings, under Library. Then run this again." \
      "La bibliothèque utilisateur de Live (User Library) est dans $LIBRARY, qui n'est pas là.
Branche son disque, ou choisis un autre dossier dans les réglages de Live, sous Library. Puis relance."
  if [ -d "$APP/helper" ]; then
    NOTE=$(say "jamkey wasn't updated. The version you had is still there, and still works." "jamkey n'a pas été mis à jour. La version que tu avais est toujours là, et marche toujours.")
  else
    first=yes NOTE=$(say "jamkey wasn't installed." "jamkey n'est pas installé.")
  fi
  mkdir -p "$APP" "$SCRIPTS" "$(dirname "$HOST")"

  # Python and the packages, in a folder named after their versions: an update only downloads them if they changed,
  # and what runs meanwhile keeps its own. The helper removes the old one later (ytdlp.py).
  env="$APP/env-$(echo "$build ${packages[*]}${sdl:+ $sdl}" | shasum | cut -c1-8)"
  if [ ! -f "$env/ready" ]; then
    say "Downloading Python, and what listens to the beats (about 55 MB)." "Téléchargement de Python, et de ce qui écoute les prods (environ 55 Mo)."
    MAKING=$env
    rm -rf "${env:?}"
    mkdir "$env"
    get "$env/python.tar.gz" "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/$build-apple-darwin-install_only_stripped.tar.gz" ||
      fail "Python couldn't be downloaded from github.com. $online" "Impossible de télécharger Python depuis github.com. $en_ligne"
    intact "$env/python.tar.gz" $sum || fail "The download of Python is damaged. Run this again." "Le téléchargement de Python est abîmé. Relance."
    tar -xzf "$env/python.tar.gz" -C "$env"
    rm "$env/python.tar.gz"
    limit 120 "$env/python/bin/python3" -m venv "$env/venv" ||
      fail "The Python that jamkey downloaded doesn't work on this Mac (macOS $MACOS)." "Le Python que jamkey a téléchargé ne marche pas sur ce Mac (macOS $MACOS)."
    limit 900 "$env/venv/bin/python" -m pip --isolated install -q --timeout 20 --retries 2 --disable-pip-version-check --no-cache-dir --no-deps --only-binary :all: "${packages[@]}" ||
      fail "Some packages couldn't be downloaded from pypi.org. $online" "Impossible de télécharger certains paquets depuis pypi.org. $en_ligne"
    if [ "$sdl" ]; then
      get "$env/sdl.zip" "https://files.pythonhosted.org/packages/0e/43/4abf8109b7c68cb73bd0f09bfd429bfbfe9767fdab952098ec4f8fb4418a/$sdl" ||
        fail "SDL2 couldn't be downloaded from pythonhosted.org. $online" "Impossible de télécharger SDL2 depuis pythonhosted.org. $en_ligne"
      intact "$env/sdl.zip" cab126a82c2bd2cd79b6cb8da906916884789c9f4f1ae4cf861f26438ce651a4 || fail "The download of SDL2 is damaged. Run this again." "Le téléchargement de SDL2 est abîmé. Relance."
      unzip -p "$env/sdl.zip" sdl2dll/dll/SDL2.framework/Versions/A/SDL2 >"$env/venv/lib/python3.11/site-packages/essentia/.dylibs/libSDL2-2.0.0.dylib"
      rm "$env/sdl.zip"
    fi
  fi
  # Better to know now than in the middle of a jam.
  if ! limit 90 "$env/venv/bin/python" helper/analyze.py /System/Library/Sounds/Submarine.aiff >/dev/null || ! limit 90 "$env/venv/bin/python" -c "import sounddevice"; then
    fail "What finds the key of a beat doesn't work on this Mac (macOS $MACOS)." "Ce qui trouve la tonalité d'une prod ne marche pas sur ce Mac (macOS $MACOS)."
  fi
  touch "$env/ready"
  MAKING=''
  say "Looking for yt-dlp, deno and ffmpeg. If Homebrew's aren't there or are old, jamkey gets its own (about 70 MB)." \
    "Recherche de yt-dlp, deno et ffmpeg. Si ceux de Homebrew ne sont pas là ou sont vieux, jamkey télécharge les siens (environ 70 Mo)."
  f=0
  PATH=/usr/bin:/bin "$env/venv/bin/python" helper/ytdlp.py || f=$?
  case $f in
    0) ;;
    3) say "Couldn't look for a newer yt-dlp. The one you have still works." "Impossible de chercher un yt-dlp plus récent. Celui que tu as marche toujours." ;;
    *) fail "jamkey can't do without yt-dlp. $online" "jamkey a besoin de yt-dlp. $en_ligne" ;;
  esac

  # Everything new is made ready beside the old, then takes its place at once.
  STAGED=yes
  unstage
  for f in helper extension templates; do
    [ ! -d $f ] || rsync -a --exclude __pycache__ $f/ "$APP/$f.new/"
  done
  rsync -a --exclude __pycache__ live/jamkey/ "$SCRIPTS/jamkey.new/"
  ln -s "${env##*/}/venv" "$APP/venv.new"
  lyrics
  not_during_a_jam
  { same helper "$APP/helper" && same live/jamkey "$SCRIPTS/jamkey" && [ "$(readlink "$APP/venv")" = "${env##*/}/venv" ]; } || new_script=yes
  if ! same extension "$APP/extension"; then
    new_page=yes
    # It starts again when its version changes (background.js). The ones up to 0.23.2 often didn't notice: they take a click.
    if grep -qs onFocusChanged "$APP/extension/background.js" && [ "$(version extension)" != "$(version "$APP/extension")" ]; then new_page=itself; fi
  fi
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
  STAGED='' NOTE=$(say "jamkey is installed, but this wasn't finished. Run it again to see what's left to do." "jamkey est installé, mais ce n'était pas fini. Relance pour voir ce qu'il reste à faire.")
  say "Installed in $APP" "Installé dans $APP"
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
    say "No lyrics on this Mac: they need macOS 26 or later and an Apple chip. Everything else works." \
      "Pas de paroles sur ce Mac : il faut macOS 26 ou plus récent et une puce Apple. Tout le reste marche."
  elif [ -x "$APP/transcribe" ] && same helper/transcribe.swift "$APP/helper/transcribe.swift"; then
    cp -p "$APP/transcribe" "$APP/transcribe.new"
  elif ! xcode-select -p >/dev/null 2>&1; then  # ask first: without the tools, macOS would open a window to install them
    say "No lyrics for now: they need Apple's command line tools. Run xcode-select --install, then this again. Everything else works." \
      "Pas de paroles pour l'instant : il manque les outils de ligne de commande d'Apple. Lance xcode-select --install, puis relance ceci. Tout le reste marche."
  elif ! limit 300 xcrun swiftc -parse-as-library -O helper/transcribe.swift -o "$APP/transcribe.new" 2>/dev/null; then
    rm -f "$APP/transcribe.new"
    say "No lyrics for now: Apple's command line tools on this Mac couldn't build what writes them. Update them in System Settings > General > Software Update, then run this again. Everything else works." \
      "Pas de paroles pour l'instant : les outils de ligne de commande d'Apple de ce Mac n'ont pas réussi à construire ce qui les écrit. Mets-les à jour dans Réglages Système > Général > Mise à jour de logiciels, puis relance ceci. Tout le reste marche."
  fi
}

can_ask() { [ ! "$YES" ] && [ -t 1 ] && { : </dev/tty; } 2>/dev/null; }  # not on stdin: that's this script

ask() { # ask ENGLISH FRENCH DEFAULT: sets ANSWER. When there's nobody to answer, it's the default.
  ANSWER=''
  if can_ask; then
    printf '\n%s ' "$(say "$1" "$2")"
    read -r ANSWER </dev/tty || echo
  fi
  ANSWER=${ANSWER:-$3}
}

# The user's latest template, the one that jamkey uses until they choose another (project.py). Nothing if they have none.
latest_template() {
  local f last=''
  for f in "$LIBRARY/Templates/"*.als; do
    case ${f##*/} in *[Bb][Aa][Cc][Kk][Uu][Pp]*) continue ;; esac
    if [ "$f" -nt "$last" ]; then last=$f; fi
  done
  last=${last##*/}
  printf '%s' "${last%.als}"
}

# A Live template with AutoTune, the first time or when asked for. Whatever goes wrong here, jamkey is installed.
add_template() {
  local python="$APP/venv/bin/python" make="$APP/helper/newtemplate.py" plugins=${JAMKEY_VST3:-/Library/Audio/Plug-Ins/VST3} mine found id=$TEMPLATE name one two more names=() i=0
  [ -f "$make" ] && [ "$TEMPLATE" != no ] || return 0
  if [ ! "$TEMPLATE" ] && [ ! "$1" ]; then return 0; fi
  if [ ! "$id" ] || [ "$id" = yes ]; then
    found=$("$python" "$make" found) || found=''
    mine=$(latest_template)
    if [ ! "$found" ]; then
      if [ "$mine" ] && [ ! "$TEMPLATE" ]; then return 0; fi  # theirs may have another AutoTune
      echo
      if compgen -G "$plugins/Auto*Tune*.vst3" >/dev/null || compgen -G "$HOME/Library/Audio/Plug-Ins/VST3/Auto*Tune*.vst3" >/dev/null; then
        say "No template: AutoTune is on this Mac as a VST3, and jamkey's template needs its Audio Unit.
You can use a set of your own, where the VST3 works too. Or open AutoTune's installer again, choose the Audio Unit (AU), then run this again with --template yes" \
          "Pas de template : AutoTune est sur ce Mac en VST3, et celui de jamkey a besoin de son Audio Unit.
Tu peux prendre un set à toi, où le VST3 marche aussi. Ou rouvre l'installateur d'AutoTune, choisis l'Audio Unit (AU), puis relance ceci avec --template yes"
      else
        say "No template for now: there's no AutoTune on this Mac. Once it's installed, run this again with --template yes" \
          "Pas de template pour l'instant : il n'y a pas d'AutoTune sur ce Mac. Une fois qu'il est installé, relance ceci avec --template yes"
      fi
      return 0
    fi
    if [ ! "$TEMPLATE" ]; then
      if [ "$mine" ]; then
        ask "You already have templates in Live. Add jamkey's too? [y/N]" "Tu as déjà des templates dans Live. Ajouter aussi celui de jamkey ? [o/N]" n
      else
        ask "jamkey needs a Live set with AutoTune on the voice. Add a template that's ready? [Y/n]" "jamkey a besoin d'un set Live avec AutoTune sur la voix. Ajouter un template tout prêt ? [O/n]" y
      fi
      [[ "$ANSWER" == [yYoO]* ]] || return 0
    fi
    id=$(head -1 <<<"$found")
    if [ "$id" != "$found" ] && can_ask; then
      echo
      while read -r name; do
        i=$((i + 1))
        case $name in autotune) name=AutoTune ;; advanced) name="AutoTune Advanced" ;; artist) name="Auto-Tune Artist" ;; esac
        echo "$i. $name"
      done <<<"$found"
      ask "Which one do you use? [1]" "Lequel utilises-tu ? [1]" 1
      if [[ "$ANSWER" == [1-9] ]] && [ "$ANSWER" -le $i ]; then id=$(sed -n "${ANSWER}p" <<<"$found"); fi
    fi
  fi
  if [ ! "$SINGERS" ]; then
    ask "Who sings? One or two names, with a comma between them. You can also just press Return:" "Qui chante ? Un ou deux noms, séparés par une virgule. Tu peux aussi juste appuyer sur Entrée :" ""
    SINGERS=$ANSWER
  fi
  IFS=, read -r one two more <<<"$SINGERS"
  for name in "$one" "$two"; do
    read -r name <<<"$name"  # without the spaces around it
    if [ "$name" ]; then names+=("$name"); fi
  done
  read -r more <<<"$more"
  if [ "$more" ]; then say "The template has two voices at most. Without: $more" "Le template a deux voix au maximum. Sans : $more"; fi
  if MADE=$("$python" "$make" make "$id" ${names[@]+"${names[@]}"}); then
    say "Template: $MADE" "Template : $MADE"
  else
    MADE=''
    say "The template couldn't be made. Everything else is installed." "Impossible de créer le template. Tout le reste est installé."
  fi
}

step() { # step ENGLISH FRENCH: a title. Its lines come after.
  N=$((N + 1))
  printf '\n%s. %s\n' $N "$(say "$@")"
}

line() { printf '   %s\n' "$(say "$@")"; }

# Live's menus are in its own language, which may not be the Mac's: in French, both names.
after_install() {
  local mine
  echo
  say "Now, what only you can do. With more details: https://jamkey.dousherve.fr/docs/install" \
    "Voici ce qu'il te reste à faire. Avec plus de détails : https://jamkey.dousherve.fr/docs/fr/install"
  step "In Ableton Live" "Dans Ableton Live"
  line "Quit Live if it's open, then open it again." "Quitte Live s'il est ouvert, puis rouvre-le."
  line "Open Settings > Tempo & MIDI. In a free Control Surface menu, choose jamkey. Leave Input and Output on None." \
    "Ouvre Réglages > Tempo & MIDI (Settings en anglais). Dans un menu Surface de contrôle (Control Surface) libre, choisis jamkey. Ne touche pas à l'entrée ni à la sortie à côté."
  if [ "$MADE" ]; then use_template; fi
  add_extension
  if [ ! "$MADE" ]; then
    mine=$(latest_template)
    if [ "$mine" ]; then
      step "Look at your template" "Regarde ton template"
      line "jamkey makes projects from your latest one, \"$mine\". To choose another, click the jamkey icon in Chrome, then Template." \
        "jamkey crée les projets à partir du plus récent, \"$mine\". Pour en choisir un autre, clique sur l'icône de jamkey dans Chrome, puis Template."
    else
      step "Make a template in Live" "Crée un template dans Live"
      line "Put AutoTune on an audio track, then choose File > Save Live Set As Template." \
        "Mets AutoTune sur une piste audio, puis choisis Fichier > Sauvegarder Set Live comme modèle (Save Live Set As Template)."
    fi
    line "It needs an audio track without AutoTune, for the beat, and no audio clip." "Il lui faut une piste audio sans AutoTune, pour la prod, et aucun clip audio."
    line "Key and Scale must show in AutoTune's panel in Live. Auto-Tune Artist does it by itself. For the others, click Configure there, then change Key and Scale in AutoTune's window." \
      "Key et Scale doivent s'afficher dans le panneau d'AutoTune, dans Live. Auto-Tune Artist le fait tout seul. Pour les autres, clique sur Configure dans ce panneau, puis change Key et Scale dans la fenêtre d'AutoTune."
    line "The set you jam in needs the same." "Le set où tu fais tes jams a besoin des mêmes choses."
  fi
  step "Play a type beat on YouTube, with a new set open in Live" "Lance une prod sur YouTube, avec un nouveau set ouvert dans Live"
  line "Its key shows under the title, and AutoTune follows." "Sa tonalité s'affiche sous le titre, et AutoTune suit."
}

# Chrome only takes an extension from someone's hand. With somebody there, show them the two things it takes.
add_extension() {
  local chrome='' f
  for f in "${JAMKEY_APPS:-/Applications}" "$HOME/Applications"; do
    if [ -d "$f/Google Chrome.app" ]; then chrome="$f/Google Chrome.app"; break; fi
  done
  step "In Google Chrome" "Dans Google Chrome"
  if [ ! "$chrome" ]; then
    line "It isn't on this Mac, and jamkey needs it. Get it from https://www.google.com/chrome, then run this again." \
      "Il n'est pas sur ce Mac, et jamkey en a besoin. Prends-le sur https://www.google.com/chrome, puis relance ceci."
    return 0
  fi
  if can_ask; then
    line "Its extensions page and jamkey's folder will open together. If one hides the other, move it aside." \
      "Sa page des extensions et le dossier de jamkey vont s'ouvrir ensemble. Si l'un cache l'autre, déplace-le."
    line "On the page, turn on Developer mode, at the top right." "Sur la page, active le Mode développeur, en haut à droite."
    line "Then drag the folder named extension onto the page. That folder itself, not a copy: Chrome reads it from there each time." \
      "Puis fais glisser le dossier nommé extension sur la page. Ce dossier-là, pas une copie : Chrome le lit à cet endroit à chaque fois."
  else
    line "Open chrome://extensions and turn on Developer mode, at the top right." "Ouvre chrome://extensions et active le Mode développeur, en haut à droite."
    line "Then drag this folder onto the page. The folder itself, not a copy: Chrome reads it from there each time." \
      "Puis fais glisser ce dossier sur la page. Ce dossier-là, pas une copie : Chrome le lit à cet endroit à chaque fois."
    line "$APP/extension" "$APP/extension"
    line "To see it in Finder: open -R \"$APP/extension\"" "Pour le voir dans le Finder : open -R \"$APP/extension\""
  fi
  line "If dragging doesn't work, click Load unpacked, drag the folder into the window that opens, and click the button to select it." \
    "Si ça ne marche pas, clique sur Charger l'extension non empaquetée, fais glisser le dossier dans la fenêtre qui s'ouvre, et clique sur le bouton pour le sélectionner."
  can_ask || return 0
  line "Then come back here for the rest." "Puis reviens ici pour la suite."
  ask "   To open them, press Return:" "   Pour les ouvrir, appuie sur Entrée :" ""
  open -a "$chrome" chrome://extensions 2>/dev/null || true
  sleep 1  # Finder last: the folder must be in front
  open -R "$APP/extension" 2>/dev/null || true
  # Nothing says whether Chrome really showed its page.
  if printf %s chrome://extensions | pbcopy 2>/dev/null; then
    line "If the page didn't open, paste its address in Chrome: chrome://extensions is already copied." "Si la page ne s'est pas ouverte, colle son adresse dans Chrome : chrome://extensions est déjà copié."
  else
    line "If the page didn't open, go to chrome://extensions in Chrome." "Si la page ne s'est pas ouverte, va sur chrome://extensions dans Chrome."
  fi
}

use_template() {
  local name=${MADE##*/}
  name=${name%.als}
  line "Open Settings > Plug-Ins and turn on Use Audio Units v2: the template needs it." "Ouvre Réglages > Plug-Ins et active Utiliser Audio Units v2 (Use Audio Units v2) : le template en a besoin."
  line "In Live's browser, click Templates, right-click \"$name\" and choose Set Default Live Set." \
    "Dans le navigateur de Live, clique sur Modèles (Templates), fais un clic droit sur \"$name\" et choisis de le mettre comme Set par défaut (Set Default Live Set)."
}

version() { sed -n 's/.*"version": "\(.*\)".*/\1/p' "$1/manifest.json" 2>/dev/null || true; }

after_update() { # after_update NEW_SCRIPT NEW_EXTENSION
  local version
  version=$(version "$APP/extension")
  echo
  say "This is jamkey $version. Your settings are as they were." "Voici jamkey $version. Tes réglages n'ont pas changé."
  if [ "$1" ] && live_is_open; then
    step "Quit Ableton Live and open it again" "Quitte Ableton Live et rouvre-le"
    line "It's still running the version before." "Il utilise encore la version d'avant."
  fi
  if [ "$2" = itself ]; then
    step "In Chrome, reload your YouTube tabs" "Dans Chrome, recharge tes onglets YouTube"
    line "First, with Live open, come back to Chrome: jamkey's extension starts again by itself. The tabs then say \"jamkey: reload this page\"." \
      "D'abord, avec Live ouvert, reviens dans Chrome : l'extension de jamkey redémarre toute seule. Les onglets affichent alors « jamkey : recharge la page »."
  elif [ "$2" ]; then
    step "In Chrome, open chrome://extensions and press the reload arrow on jamkey" "Dans Chrome, ouvre chrome://extensions et clique sur la flèche qui recharge jamkey"
    line "Then reload your YouTube tabs." "Puis recharge tes onglets YouTube."
  fi
  if [ "$MADE" ]; then
    step "To use the template, in Ableton Live" "Pour utiliser le template, dans Ableton Live"
    use_template
  fi
  [ $N != 0 ] || say "There's nothing else to do." "Il n'y a rien d'autre à faire."
}

uninstall() {
  local brew='' f
  not_during_a_jam
  ! live_is_open || fail "Quit Ableton Live first, then run this again." "Quitte d'abord Ableton Live, puis relance."
  find_library
  f=$(cat "$APP/user-library" 2>/dev/null) || f=''
  if [ -d "$APP/venv" ] && [ ! -e "$APP/venv/../yt-dlp" ] && [ ! -d "$APP/python" ]; then brew=yes; fi
  rm -rf "${SCRIPTS:?}/jamkey" "${HOST:?}"
  if [ "$f" ]; then rm -rf "${f:?}/Remote Scripts/jamkey"; fi
  # Only what jamkey put there, name by name.
  rm -rf "${APP:?}"/{env-*,python,python.new} "${APP:?}"/{venv,helper,extension,templates,transcribe}{,.new,.old} \
    "${APP:?}"/{settings,beats,phone,phone-list,downloads,recording}.{json,tmp} "${APP:?}"/{helper.log,live-app,user-library,.DS_Store}
  echo
  if [ -d "$APP" ] && ! rmdir "$APP" 2>/dev/null; then say "Something else is in $APP, so that folder stays." "Il y a autre chose dans $APP : ce dossier reste."; fi
  say "jamkey is removed, with its settings and the keys it remembered. What stays:" "jamkey est désinstallé, avec ses réglages et les tonalités qu'il avait retenues. Ce qui reste :"
  say "- your jams, beats and projects, in $HOME/Music/jamkey or in the folders you chose" "- tes jams, tes prods et tes projets, dans $HOME/Music/jamkey ou dans les dossiers que tu as choisis"
  say "- your Live templates, even jamkey's, in $LIBRARY/Templates" "- tes templates Live, même celui de jamkey, dans $LIBRARY/Templates"
  if [ "$brew" ]; then say "- yt-dlp, deno and ffmpeg from Homebrew, which jamkey used" "- yt-dlp, deno et ffmpeg de Homebrew, que jamkey utilisait"; fi
  echo
  say "To finish:" "Pour finir :"
  step "In Live, open Settings > Tempo & MIDI" "Dans Live, ouvre Réglages > Tempo & MIDI (Settings en anglais)"
  line "If a Control Surface menu still says jamkey, choose None." "Si un menu Surface de contrôle (Control Surface) affiche encore jamkey, choisis Aucun (None)."
  step "In Chrome, open chrome://extensions" "Dans Chrome, ouvre chrome://extensions"
  line "Click Remove on jamkey." "Clique sur Supprimer, sous jamkey."
}

{ main "${BASH_SOURCE[0]:-}" "$@" </dev/null; exit; }
