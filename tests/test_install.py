"""install.sh in throwaway homes, with pretend downloads and a pretend Python: what it asks, says, keeps and removes. No internet, nothing outside its folder."""
import json, os, pathlib, pty, re, select, shutil, subprocess, sys, tempfile, time, zipfile
ROOT = pathlib.Path(__file__).parent.parent; TMP = pathlib.Path(tempfile.mkdtemp()).resolve(); STUBS = TMP / "stubs"; SOURCE = TMP / "source/jamkey-main"; STUBS.mkdir()
for d in ("helper", "extension", "live", "templates"):
    if (ROOT / d).exists(): shutil.copytree(ROOT / d, SOURCE / d, ignore=shutil.ignore_patterns("__pycache__"))
shutil.copy(ROOT / "install.sh", SOURCE); (SOURCE / "helper/newtemplate.py").write_text("# the pretend Python answers for it")
SCRIPT = (ROOT / "install.sh").read_bytes(); TAR = TMP / "jamkey.tar.gz"
def pack(): subprocess.run(["/usr/bin/tar", "-czf", TAR, "-C", SOURCE.parent, "jamkey-main"], check=True)
pack()

def stub(name, text): (STUBS / name).write_text("#!/bin/sh\n" + text); (STUBS / name).chmod(0o755)
stub("python", '''case "$*" in
  *"${FAKE_STUCK:-nothing}"*) exec sleep 50 ;;
  "-m venv "*) mkdir -p "$3/bin"; cp "$0" "$3/bin/python" ;;
  *" pip "*) echo pip "$@" >> "$HOME/calls"; mkdir -p "$(dirname "$0")/../lib/python3.11/site-packages/essentia/.dylibs"; exit ${FAKE_PIP:-0} ;;
  *ytdlp.py) exit ${FAKE_YT:-0} ;;
  *"newtemplate.py found") printf "$FAKE_FOUND" ;;
  *"newtemplate.py make"*) shift; printf "%s|" "$@" > "$HOME/made"; echo "/Templates/jamkey.als"; exit ${FAKE_MAKE:-0} ;;
esac''')
stub("curl", f'''was=; for a; do [ "$was" != -o ] || out=$a; was=$a; done; for a; do case "$a" in *pysdl2*) echo "$a" >> "$HOME/calls"; [ ! "$FAKE_NO_SDL" ] || exit 6; cp "{TMP}/sdl.zip" "$out"; exit;; *python-build-standalone*) echo "$a" >> "$HOME/calls"; [ ! "$FAKE_OFFLINE" ] || exit 6; mkdir -p "$HOME/p/python/bin"; cp "{STUBS}/python" "$HOME/p/python/bin/python3"; /usr/bin/tar -czf "$out" -C "$HOME/p" python; rm -r "$HOME/p"; exit;; esac; done; exec /usr/bin/curl "$@"''')
stub("perl", 'e=$1 code=$2; shift 3; exec /usr/bin/perl "$e" "$code" ${FAKE_PATIENCE:-50} "$@"')  # what install.sh limits, sooner
stub("shasum", 'case "$*" in *-c*) exit ${FAKE_SUM:-0};; esac; exec /usr/bin/shasum "$@"')
stub("sw_vers", 'echo ${FAKE_MACOS:-$(/usr/bin/sw_vers -productVersion)}'); stub("sysctl", '[ ! "$FAKE_INTEL" ] || exit 1; exec /usr/sbin/sysctl "$@"')
with zipfile.ZipFile(TMP / "sdl.zip", "w") as z: z.writestr("sdl2dll/dll/SDL2.framework/Versions/A/SDL2", "SDL2")
stub("defaults", 'printf "$FAKE_LANGUAGES"'); stub("open", 'echo "$@" >> "$HOME/opened"; exit ${FAKE_OPEN:-0}'); (TMP / "apps/Google Chrome.app").mkdir(parents=True); stub("pbcopy", 'cat > "$HOME/copied"'); stub("xcode-select", "exit 2"); stub("xcrun", 'touch "$HOME/window"; exit 1')

class Mac:
    def __init__(self, **env):
        self.home = pathlib.Path(tempfile.mkdtemp(dir=TMP)); self.app = self.home / "Library/Application Support/jamkey"; self.live = self.home / "Music/Ableton/User Library"
        self.env = {"HOME": str(self.home), "TMPDIR": str(self.home), "PATH": f"{STUBS}:/usr/bin:/bin:/usr/sbin:/sbin", "JAMKEY_SOURCE": f"file://{TAR}", "JAMKEY_LANGUAGE": "en", "JAMKEY_VST3": str(TMP / "nothing"), "JAMKEY_APPS": str(TMP / "apps"), **env}
    def run(self, *args, script=SCRIPT, **env):
        """Piped, with nobody to answer."""
        p = subprocess.run(["/bin/bash", "-s", "--", *args], input=script, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**self.env, **env}, start_new_session=True, timeout=60); self.said = p.stdout.decode(); return p.returncode
    def talk(self, answers, *args, **env):
        """Piped, in a Terminal: each answer once there's a new question."""
        (self.home / "in").write_bytes(SCRIPT); pid, fd = pty.fork()
        if not pid: os.execve("/bin/sh", ["sh", "-c", 'cat "$HOME/in" | /bin/bash -s -- "$@"', "sh", *args], {**self.env, **env})
        self.said, left, until = "", list(answers), time.time() + 60
        while time.time() < until:
            if select.select([fd], [], [], .1)[0]:
                if not (more := os.read(fd, 9999)): break
                self.said += more.decode()
            if re.search(r"(To open them|Pour les ouvrir)[^\n]*: $", self.said): assert not (self.home / "opened").exists(); os.write(fd, b"\n"); self.said += "\n"
            elif left and re.search(r"(\]|Return:|Entrée :) $", self.said): os.write(fd, left.pop(0).encode() + b"\n"); self.said += "\n"
        os.close(fd); assert not left, (left, self.said); return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    def files(self): return sorted(str(p.relative_to(self.home)) for p in self.home.rglob("*"))
    def templates(self): (self.live / "Templates").mkdir(parents=True); (self.live / "Templates/Mine.als").write_text("x")
    def made(self): return (self.home / "made").read_text() if (self.home / "made").exists() else None
    def clean(self): return not [f for f in self.files() if re.search(r"\.(new|old)(/|$)|(^|/)tmp\.|python\.tar", f)]

def process(m, *command):
    """Something that looks like ours, for ps and pgrep."""
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", *command])

def test_a_cut_download():
    m = Mac(); cuts = [*range(0, len(SCRIPT) - 90, 900), *range(len(SCRIPT) - 90, len(SCRIPT) - 1)]  # the last one only lacks the end of the line
    for n in cuts[:-1]: m.run("uninstall", script=SCRIPT[:n]); assert not m.files() and "removed" not in m.said and "Downloading" not in m.said, (n, m.said)

def test_first_install():
    m = Mac(FAKE_FOUND="advanced\\nartist\\n"); assert m.run() == 0 and m.clean(), m.said
    assert os.readlink(m.app / "venv").startswith("env-") and (m.app / "helper/server.py").exists() and (m.live / "Remote Scripts/jamkey/__init__.py").exists() and not (m.home / "window").exists() and "xcode-select --install" in m.said or "No lyrics on this Mac" in m.said, m.said
    host = json.loads((m.home / "Library/Application Support/Google/Chrome/NativeMessagingHosts/com.jamkey.live.json").read_text()); assert pathlib.Path(host["path"]) == m.app / "helper/open_live.sh" and os.access(host["path"], os.X_OK)
    assert m.made() == "make|advanced|" and "Audio Units" in m.said and str(m.app / "extension") in m.said and not (m.home / "copied").exists() and "[Y/n]" not in m.said, m.said
    m = Mac(FAKE_FOUND="autotune\\n"); m.templates(); assert m.run() == 0 and m.made() is None and "Audio Units" not in m.said, m.said  # their own template is enough
    m = Mac(); assert m.run() == 0 and "no AutoTune" in m.said and m.made() is None, m.said
    m = Mac(FAKE_FOUND="autotune\\n", FAKE_MAKE="1"); assert m.run() == 0 and "couldn't be made" in m.said and "Load unpacked" in m.said, m.said

def test_the_extension():
    opened = lambda m: (m.home / "opened").read_text() if (m.home / "opened").exists() else None; both = lambda m: f"-a {TMP}/apps/Google Chrome.app chrome://extensions\n-R {m.app}/extension\n"
    for env in ({}, {"FAKE_OPEN": "1"}): m = Mac(**env); assert m.talk([]) == 0 and opened(m) == both(m) and (m.home / "copied").read_text() == "chrome://extensions" and "already copied" in m.said and m.said.index("not a copy") < m.said.index("To open them") < m.said.index("Play a type beat"), m.said
    for go in (lambda m: m.run(), lambda m: m.talk([], "--yes")): m = Mac(); assert go(m) == 0 and opened(m) is None and not (m.home / "copied").exists() and "To open them" not in m.said and f'open -R "{m.app}/extension"' in m.said and "Load unpacked" in m.said, m.said  # nobody there
    m = Mac(JAMKEY_APPS=str(TMP / "nothing")); assert m.talk([]) == 0 and opened(m) is None and "google.com/chrome" in m.said and "Developer mode" not in m.said and "Play a type beat" in m.said, m.said
    own = m.home / "Applications/Google Chrome.app"; own.mkdir(parents=True); assert m.talk([]) == 0 and opened(m).startswith(f"-a {own} chrome"), m.said
    m = Mac(JAMKEY_LANGUAGE="fr"); assert m.talk([]) == 0 and opened(m) == both(m) and "Mode développeur" in m.said and "pas une copie" in m.said, m.said; m = Mac(JAMKEY_LANGUAGE="fr", JAMKEY_APPS=str(TMP / "nothing")); assert m.talk([]) == 0 and "Prends-le" in m.said, m.said

def test_answers():
    m = Mac(FAKE_FOUND="advanced\\nautotune\\nartist\\n"); assert m.talk(["", "3", " Nova ,  El Niño "]) == 0 and m.made() == "make|artist|Nova|El Niño|", m.said
    m = Mac(FAKE_FOUND="advanced\\nautotune\\n"); assert m.talk(["", "9", ""]) == 0 and m.made() == "make|advanced|", m.said
    m = Mac(FAKE_FOUND="autotune\\n"); assert m.talk(["n"]) == 0 and m.made() is None, m.said
    m = Mac(FAKE_FOUND="autotune\\n"); m.templates(); assert m.talk([""]) == 0 and m.made() is None; m = Mac(FAKE_FOUND="autotune\\n"); m.templates(); assert m.talk(["y", "A, B, C"]) == 0 and m.made() == "make|autotune|A|B|" and "Without: C" in m.said, m.said
    m = Mac(FAKE_FOUND="autotune\\nartist\\n"); assert m.talk([], "--yes") == 0 and m.made() == "make|autotune|", m.said  # said in advance
    m = Mac(FAKE_FOUND="autotune\\n"); assert m.run("--template", "artist", "--singers", "A,B") == 0 and m.made() == "make|artist|A|B|", m.said
    m = Mac(FAKE_FOUND="autotune\\n"); assert m.run("--template", "no") == 0 and m.made() is None
    for wrong in (["--template"], ["--template", "x"], ["--singers"], ["--what"]): m = Mac(); assert m.run(*wrong) == 1 and not m.files(), m.said
    assert m.run("--help") == 0 and "uninstall" in m.said and not m.files()

def test_french():
    french = {"JAMKEY_LANGUAGE": "", "FAKE_LANGUAGES": '(\n    "fr-FR",\n    "en-US"\n)\n'}; english = re.compile(r"\b(the|your|you|this|Open|Click|Run|jamkey is|wasn't)\b(?! Live Set)")
    def right(m): said = re.sub(r"\([^)]*\)", "", m.said.replace(str(m.home), "")); assert not english.search(said), (english.search(said), m.said)  # Live's English names are between brackets
    m = Mac(FAKE_FOUND="advanced\\nartist\\n", **french); assert m.talk(["oui", "2", "Nova"]) == 0 and m.made() == "make|artist|Nova|" and "[O/n]" in m.said and "Installé dans" in m.said and "Lequel" in m.said and "/docs/fr/install" in m.said and "Charger l'extension non empaquetée" in m.said and "Surface de contrôle (Control Surface)" in m.said, m.said; right(m)
    m = Mac(FAKE_FOUND="artist\\n", **french); m.templates(); assert m.talk([""]) == 0 and m.made() is None and "[o/N]" in m.said and '"Mine"' in m.said and "aucun clip audio" in m.said and "Audio Units" not in m.said, m.said; right(m)
    assert m.run("--help") == 0 and "désinstaller" in m.said; assert m.run("--what") == 1 and "ne connaît pas" in m.said; (m.app / "beats.json").write_text("{}"); assert m.run() == 0 and "rien d'autre à faire" in m.said, m.said; right(m)
    assert m.run(FAKE_YT="3") == 0 and "marche toujours" in m.said; right(m); assert m.run(FAKE_YT="1") == 1 and "pas été mis à jour" in m.said, m.said; right(m); assert m.run("uninstall") == 0 and "désinstallé" in m.said, m.said; right(m)
    for env in ({"FAKE_OFFLINE": "1"}, {"FAKE_SUM": "1"}, {"FAKE_PIP": "1"}, {"JAMKEY_SOURCE": f"file://{TMP}/nothing"}, {"FAKE_FOUND": ""}): m = Mac(**{**french, **env}); m.run(); right(m); assert re.search("[Rr]elance", m.said), m.said
    m = Mac(**french); assert m.run("--lang", "en") == 0 and "Installed in" in m.said and "Installé" not in m.said; m = Mac(); assert m.run("--lang", "fr") == 0 and "Installé dans" in m.said and "Installed" not in m.said, m.said; assert m.run("--lang", "de") == 1
    for languages in ('(\n    "en-FR",\n    "fr-FR"\n)\n', "(\n    de\n)\n", ""): m = Mac(JAMKEY_LANGUAGE="", FAKE_LANGUAGES=languages); assert m.run() == 0 and "Installed in" in m.said, m.said
    m = Mac(JAMKEY_LANGUAGE="", FAKE_LANGUAGES="(\n    fr\n)\n"); assert m.run() == 0 and "Installé dans" in m.said

def test_only_a_vst3():
    m = Mac(); plugin = m.home / "Library/Audio/Plug-Ins/VST3/Auto-Tune Artist.vst3"; plugin.mkdir(parents=True); assert m.talk([]) == 0 and "as a VST3" in m.said and "no AutoTune" not in m.said and "Make a template in Live" in m.said and "Audio Units v2" not in m.said, m.said
    m = Mac(JAMKEY_VST3=str(plugin.parent)); m.templates(); assert m.talk([]) == 0 and "VST3" not in m.said and 'latest one, "Mine"' in m.said, m.said  # nothing to ask, and theirs works
    assert m.run("--template", "yes") == 0 and "as a VST3" in m.said and m.made() is None, m.said

def test_their_templates():
    m = Mac(FAKE_FOUND="artist\\n"); m.templates(); t = m.live / "Templates"
    for name, at in (("Old", 1), ("New & é", 3), ("New (Backup)", 4)): (t / f"{name}.als").write_text("x"); os.utime(t / f"{name}.als", (at, at))
    os.utime(t / "Mine.als", (2, 2)); assert m.talk([""]) == 0 and 'latest one, "New & é"' in m.said, m.said
    m = Mac(FAKE_FOUND="artist\\n"); t = m.live / "Templates"; t.mkdir(parents=True); (t / "Set backup.als").write_text("x"); assert m.talk(["n"]) == 0 and "[Y/n]" in m.said and "Make a template in Live" in m.said, m.said

def test_updates():
    m = Mac(FAKE_FOUND="autotune\\n"); m.run("--template", "no"); calls = (m.home / "calls").read_text(); mine = {f: f'{{"{f}": 1}}' for f in ("settings.json", "beats.json", "phone.json", "phone-list.json")}
    for f, text in mine.items(): (m.app / f).write_text(text)
    jam = m.home / "Music/jamkey/Prods/x.wav"; jam.parent.mkdir(parents=True); jam.write_text("x"); kept = lambda: all((m.app / f).read_text() == text for f, text in mine.items()) and jam.exists()
    assert m.talk([]) == 0 and "nothing else to do" in m.said and m.made() is None and (m.home / "calls").read_text() == calls and kept(), m.said  # asks nothing, downloads nothing again
    manifest = SOURCE / "extension/manifest.json"; now = manifest.read_text(); newer = re.sub(r'("version": ").*?"', r'\g<1>99.0"', now); assert newer != now
    try:
        manifest.write_text(newer); pack(); assert m.run() == 0 and "This is jamkey 99.0" in m.said and "starts again by itself" in m.said and "reload this page" in m.said and "reload your YouTube tabs" in m.said and "reload arrow" not in m.said, m.said
        assert m.run() == 0 and "nothing else to do" in m.said; manifest.write_text(now); (m.app / "extension/background.js").write_text("// an older one: chrome.runtime.reload()"); pack(); assert m.run() == 0 and "reload arrow" in m.said and "by itself" not in m.said, m.said  # that one can't yet
        manifest.write_text(newer); pack(); assert m.run("--lang", "fr") == 0 and "redémarre toute seule" in m.said, m.said
    finally: manifest.write_text(now); pack(); m.run()
    live = process(m, str(m.app / "helper/server.py")); time.sleep(.3); page = SOURCE / "extension/popup.js"; script = SOURCE / "live/jamkey/__init__.py"; was = page.read_text(), script.read_text()
    try:
        page.write_text(was[0] + "\n//"); pack(); assert m.run() == 0 and "reload arrow" in m.said and "Quit Ableton" not in m.said, m.said
        script.write_text(was[1] + "\n#"); pack(); assert m.run() == 0 and "reload arrow" not in m.said and "Quit Ableton" in m.said and kept(), m.said
        assert m.run("uninstall") == 1 and "Quit Ableton Live first" in m.said and kept()
    finally: live.kill(); live.wait(); page.write_text(was[0]); script.write_text(was[1]); pack()
    assert m.run("--template", "yes") == 0 and m.made() == "make|autotune|"  # changed their mind

def test_a_homebrew_venv():
    m = Mac(); (m.app / "helper").mkdir(parents=True); (m.app / "venv/bin").mkdir(parents=True); (m.app / "venv/bin/python").write_text("old"); (m.app / "transcribe").write_text("old"); (m.app / "beats.json").write_text("{}")
    assert m.run() == 0 and os.readlink(m.app / "venv").startswith("env-") and m.clean() and not (m.app / "transcribe").exists(), m.said

def test_failures():
    for env in ({"FAKE_OFFLINE": "1"}, {"FAKE_SUM": "1"}, {"FAKE_PIP": "1"}, {"FAKE_YT": "1"}, {"JAMKEY_SOURCE": f"file://{TMP}/nothing"}, {"JAMKEY_SOURCE": f"file://{STUBS}/curl"}):
        m = Mac(); assert m.run(**env) == 1 and "again" in m.said and not (m.app / "helper").exists() and m.clean(), (env, m.said)  # the first time
        m.run(); shutil.rmtree(next(m.app.glob("env-*")) / "venv"); next(m.app.glob("env-*/ready")).unlink(); (m.app / "venv").unlink(); (m.app / "venv").mkdir(); (m.app / "venv/old").touch(); (m.app / "helper/old").touch(); (m.live / "Remote Scripts/jamkey/old").touch()
        assert m.run(**env) == 1 and (m.app / "venv/old").exists() and (m.app / "helper/old").exists() and (m.live / "Remote Scripts/jamkey/old").exists() and m.clean(), (env, m.said)  # and an update: all of the old one is there

def test_what_never_answers():
    for stuck in ("analyze.py", "import sounddevice", "-m venv", " pip "):
        m = Mac(FAKE_STUCK=stuck, FAKE_PATIENCE="1"); start = time.time(); assert m.run() == 1 and time.time() - start < 20 and "No answer after" in m.said and "jamkey wasn't installed" in m.said and not (m.app / "helper").exists() and m.clean() and not list(m.app.glob("env-*")), (stuck, m.said)
        assert ("What finds the key of a beat doesn't work on this Mac" in m.said) == (stuck in ("analyze.py", "import sounddevice")) and "Alarm" not in m.said and "Killed" not in m.said, m.said
        assert not subprocess.run(["/usr/bin/pgrep", "-f", str(m.home)], capture_output=True).stdout, stuck  # it's stopped, not left behind
    m = Mac(FAKE_STUCK="analyze.py", FAKE_PATIENCE="1", JAMKEY_LANGUAGE="fr"); assert m.run() == 1 and "Pas de réponse après" in m.said and "ne marche pas sur ce Mac" in m.said, m.said

def test_intel():
    def got(m): calls = (m.home / "calls").read_text(); return re.search(r"cpython-(3\.\d+).*?(aarch64|x86_64)", calls).groups(), re.search(r"essentia==\S+", calls)[0][-7:], [p.read_text() for p in m.app.glob("env-*/venv/lib/python3.11/site-packages/essentia/.dylibs/libSDL2-2.0.0.dylib")]
    new, old = (("3.14", "x86_64"), "dev1438", []), (("3.11", "x86_64"), "dev1110", ["SDL2"])
    for env, expected in (({"FAKE_MACOS": "15.7"}, new), ({"FAKE_MACOS": "26.2"}, new), ({"FAKE_MACOS": "14.8"}, old), ({"FAKE_MACOS": "12.7.6"}, old), ({"FAKE_MACOS": "26.2", "JAMKEY_OLD_MAC": "1"}, old)):
        m = Mac(FAKE_INTEL="1", **env); assert m.run() == 0 and got(m) == expected and m.clean() and not list(m.app.glob("env-*/sdl.zip")), (env, m.said)
    for env in ({"FAKE_INTEL": "1", "FAKE_MACOS": "11.7"}, {"FAKE_MACOS": "14.8"} if os.uname().machine == "arm64" else {"FAKE_INTEL": "1", "FAKE_MACOS": "10.15"}): m = Mac(**env); assert m.run() == 1 and "Too old" in m.said and not m.app.exists(), m.said
    m = Mac(FAKE_INTEL="1", FAKE_MACOS="13.7", FAKE_NO_SDL="1"); assert m.run() == 1 and "SDL2 couldn't be downloaded" in m.said and m.clean() and not list(m.app.glob("env-*")), m.said

def test_during_a_jam():
    m = Mac(); m.run(); (m.app / "helper/old").touch(); jam = process(m, "record.py")
    try:
        (m.app / "recording.json").write_text(json.dumps({"folder": "/x", "pid": jam.pid}))
        for args in ([], ["uninstall"]): assert m.run(*args) == 1 and "being recorded" in m.said and (m.app / "helper/old").exists(), m.said
    finally: jam.kill(); jam.wait()
    assert m.run() == 0 and not (m.app / "helper/old").exists(), m.said  # left by a crash: that recorder is gone

def test_the_user_library():
    def prefs(m, version, folder, at):
        f = m.home / f"Library/Preferences/Ableton/Live {version}/Library.cfg"; f.parent.mkdir(parents=True); f.write_text(f'<?xml version="1.0"?><Ableton><ContentLibrary><UserLibrary><LibraryProject Id="0"><ProjectName Value="User Library" /><ProjectPath Value="{folder}" /></LibraryProject></UserLibrary></ContentLibrary></Ableton>'); os.utime(f, (at, at))
    m = Mac(); mine = m.home / "Été & co/User Library"; mine.mkdir(parents=True); prefs(m, "11.3", m.home / "gone", 1); prefs(m, "12.4", str(mine.parent).replace("&", "&amp;"), 2)
    assert m.run() == 0 and (mine / "Remote Scripts/jamkey/__init__.py").exists() and not m.live.exists() and (m.app / "user-library").read_text() == f"{mine}\n", m.said
    said = subprocess.run([sys.executable, "-c", "import settings; print(settings.TEMPLATES)"], cwd=m.app / "helper", capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "JAMKEY_TEMPLATES": ""}); assert said.stdout == f"{mine}/Templates\n", said
    assert m.run("uninstall") == 0 and not (mine / "Remote Scripts/jamkey").exists() and not m.app.exists(), m.said
    m = Mac(); prefs(m, "12.4", "/Volumes/Unplugged", 1); assert m.run() == 1 and "Connect its disk" in m.said and not m.app.exists(), m.said
    m = Mac(); prefs(m, "12.4", "", 1); assert m.run() == 0 and m.live.exists(), m.said

def test_what_hears_the_bars():
    m = Mac(); m.run(); model = m.app / "helper/bars.npz"; same = lambda: model.read_bytes() == (ROOT / "helper/bars.npz").read_bytes(); assert same()
    model.write_bytes(b"an older one"); assert m.run() == 0 and same() and m.run("uninstall") == 0 and not model.exists(), m.said

def test_uninstall():
    m = Mac(FAKE_FOUND="autotune\\n"); m.templates(); m.run(); jam = m.home / "Music/jamkey/jam/voice.wav"; jam.parent.mkdir(parents=True); jam.write_text("x"); other = m.live / "Remote Scripts/Other"; other.mkdir()
    for f in ("settings.json", "beats.json", "phone.json", "phone-list.json", "downloads.json", "helper.log", "live-app"): (m.app / f).touch()
    assert m.run("uninstall") == 0 and not m.app.exists() and not (m.live / "Remote Scripts/jamkey").exists() and "from Homebrew" in m.said and "chrome://extensions" in m.said, m.said
    assert jam.exists() and other.exists() and (m.live / "Templates/Mine.als").exists() and not [f for f in m.files() if "com.jamkey" in f]
    m.run(); (m.app / "mine.txt").touch(); assert m.run("uninstall") == 0 and [p.name for p in m.app.iterdir()] == ["mine.txt"] and "stays" in m.said, m.said

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_") and (len(sys.argv) < 2 or n in sys.argv): f(); print("ok  ", n)
    shutil.rmtree(TMP)
