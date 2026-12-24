"""Every text has its French, with the same values in it, and each reader gets their own language. No internet, no Ableton."""
import ast, html.parser, json, os, pathlib, re, tempfile, time
ROOT = pathlib.Path(__file__).parent.parent
from test_jam import Rig, A
import lang

def values(text): return sorted(re.findall(r"\{(\w+)\}", text))

def check(texts, french, where):
    """Nothing missing, nothing left over, the same values, and French typography."""
    assert not (missing := set(texts) - set(french)), f"{where}: no French for {missing}"
    assert not (unused := set(french) - set(texts)), f"{where}: not said anywhere: {unused}"
    for en, fr in french.items():
        assert fr.strip() and values(en) == values(fr), (where, en, fr)
        assert not re.search(r"\w[?!;»]|\w:(?!\w)|«\w|\.\.\.|\"|\u00a0|\u202f|\s\s", fr), (where, "typography", fr)

def constants(node):
    """The texts an expression can be, as in say("a" if x else "b"). None: something else."""
    if isinstance(node, ast.Constant): return [node.value] if isinstance(node.value, str) else []
    if isinstance(node, ast.IfExp): a, b = constants(node.body), constants(node.orelse); return None if a is None or b is None else a + b

def test_helper():
    said = []
    for file in (ROOT / "helper").glob("*.py"):
        for node in ast.walk(ast.parse(file.read_text())):
            where = f"{file.name}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "say" and file.name != "lang.py":
                texts = constants(node.args[0]); assert texts, f"{where}: say() needs its text right there"; said += texts
                for t in texts: assert values(t) == sorted(k.arg for k in node.keywords), (where, t)
            # What the user sees goes through say().
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and getattr(node.exc.func, "id", getattr(node.exc.func, "attr", "")) in ("Problem", "Missing", "LookupError"):
                assert isinstance(node.exc.args[0], (ast.Call, ast.Name)), f"{where}: not said"
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") in ("problem", "wrong") for t in node.targets):
                assert not isinstance(node.value, ast.JoinedStr) and not constants(node.value), f"{where}: not said"
    check(said, lang.FRENCH, "helper/lang.py")

class Texts(html.parser.HTMLParser):
    """What a page says in its HTML, except in translate="no"."""
    def __init__(self, page): super().__init__(); self.found, self.open = [], []; self.feed(page)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs); self.found += [a[k] for k in ("title", "aria-label", "placeholder", "alt") if a.get(k)] if not self.quiet() else []
        if tag not in ("meta", "link", "img", "input", "br", "hr"): self.open.append((tag, tag in ("style", "script") or a.get("translate") == "no"))
    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag, attrs); self.open and self.open[-1][0] == tag and self.open.pop()
    def handle_endtag(self, tag):
        while self.open and self.open.pop()[0] != tag: pass
    def handle_data(self, data): self.found += [data.strip()] if re.search(r"[^\W\d_]", data) and not self.quiet() else []
    def quiet(self): return any(q for _, q in self.open)

STRING = r'"((?:[^"\\\n]|\\.)*)"'

def test_extension():
    ext = ROOT / "extension"; lines = re.findall(rf"^  {STRING}: {STRING},$", re.search(r"const FRENCH = \{\n(.*?)\n\};", (ext / "lang.js").read_text(), re.S)[1], re.M); french = dict(lines); said, left = [], []
    assert len(lines) == len(french) == len([l for l in (ext / "lang.js").read_text().split("const FRENCH")[1].split("\n};")[0].split("\n")[1:] if l.startswith('  "')]), "twice the same text, or a line written in another way"
    for page in ext.glob("*.html"): said += Texts(page.read_text()).found; assert 'src="lang.js"' in page.read_text(), page.name
    for file in ext.glob("*.js"):
        if file.name == "lang.js": continue
        code = re.sub(r"(?m)(^|\s)//.*$", "", file.read_text())
        for block in re.findall(r"\.innerHTML = `(.*?)`;", code, re.S): said += Texts(block).found
        code = re.sub(r"\.innerHTML = (`.*?`|'.*?');", "", code, flags=re.S)
        for m in re.finditer(r"(?<![\w.$])t\(", code):
            text = re.match(STRING, code[m.end():]); assert text, f"{file.name}: t() needs its text right there: {code[m.start():m.end() + 60]}"; said.append(text[1])
            given = re.match(r", \{(.*?)\}[,)]", code[m.end() + text.end():], re.S); given = re.sub(r"\([^()]*\)", "", given[1]) if given else ""
            if values(text[1]) and not re.match(r", [a-z]\w*\)", code[m.end() + text.end():]): assert all(re.search(rf"\b{v}\b", given) for v in values(text[1])), (file.name, text[1], given)
        counted = re.findall(rf"\bcount\([^\"]*?, {STRING}, {STRING}\)", code); assert len(counted) == len(re.findall(r"(?<!\.)\bcount\(", code)), f"{file.name}: count() needs its two texts right there"; said += [t for pair in counted for t in pair]
        # Words left outside t(): two in a row, or one with a capital.
        rest = re.sub(rf"(?<![\w.$])t\({STRING}|\bcount\([^\"]*?, {STRING}, {STRING}\)", "", code)
        for a, b in re.findall(rf"{STRING}|`([^`]*)`", rest):
            text = re.sub(r"\$\{[^{}]*\}", "", a or b)
            if (re.search(r"[^\W\d_]{2,} [^\W\d_]{2,}", text) or re.match(r"[A-Z][a-z]{2,}|[a-z]+: ", text)) and text[0] not in "#." and text not in NOT_SAID: left.append(f"{file.name}: {text!r}")
    assert not left, f"not translated: {left}"
    check([t for t in said if t != "jamkey"], french, "extension/lang.js")

NOT_SAID = {"Content-Type", "Enter", "Escape", "KeyK", "Space", "header img", "line packed", "AbortError", "NotAllowedError", "not found", "height: 28px; margin-top: 4px"}  # code (selectors start with # or .)

def test_manifest():
    ext = ROOT / "extension"; en, fr = (json.loads((ext / "_locales" / l / "messages.json").read_text()) for l in ("en", "fr")); manifest = (ext / "manifest.json").read_text()
    assert json.loads(manifest)["default_locale"] == "en"
    check(re.findall(r"__MSG_(\w+)__", manifest), {k: v["message"] for k, v in fr.items()}, "_locales/fr"); assert set(en) == set(fr) and all(len(x["description"]["message"]) <= 132 for x in (en, fr))  # Chrome's limit

def test_live():
    """The control script, with a pretend Live around it."""
    import json, sys, types
    from types import SimpleNamespace as Thing
    text = (ROOT / "live/jamkey/__init__.py").read_text(); shown = []
    class Surface:
        def __init__(self, song): self._song = song
        def song(self): return self._song
        def show_message(self, text): shown.append(text)
        log_message = lambda self, text: None
        def update_display(self): pass
    fake = types.ModuleType("_Framework.ControlSurface"); fake.ControlSurface = Surface;
    sys.modules.update({"Live": Thing(Application=Thing(get_application=lambda: Thing(view=Thing(show_view=lambda *_: None, focus_view=lambda *_: None)))), "_Framework": types.ModuleType("_Framework"), "_Framework.ControlSurface": fake})
    live = types.ModuleType("live"); exec(compile(text, "live", "exec"), live.__dict__)
    said = [c for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "say" for c in constants(n.args[1])]
    check(said, live.FRENCH, "live/jamkey")
    assert not [n.lineno for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "show_message" and not isinstance(n.args[0], ast.Call)], "not said"
    class Clip: pass
    class Track:
        has_audio_input = can_be_armed = True; can_have_chains = arm = False
        def __init__(self, name, tuned): self.name, self.arrangement_clips, self.made, self.lanes, self.devices = name, [], [], [], [Tuner()] if tuned else []
        def create_audio_clip(self, path, at): self.made.append(c := Clip()); return c
        def duplicate_clip_to_arrangement(self, clip, at): pass
        def delete_clip(self, clip): pass
        def create_take_lane(self): self.lanes.append(t := Track("", False)); return t
    class Menu:
        min, value = 0, 0
        def __init__(self, name, values): self.name, self.values, self.max = name, values, len(values) - 1
        def str_for_value(self, v): return self.values[int(v)]
    class Tuner:
        class_name = "PluginDevice"; class_display_name = "AutoTune"; can_have_chains = False
        def __init__(self): self.parameters = [Menu("Key", live.NAMES), Menu("Scale", ["Chromatic", "Major", "Minor"])]
    folder = pathlib.Path(tempfile.mkdtemp()); (folder / "x.als").write_bytes(b"set"); voice = Track("Nova", True)
    song = Thing(tracks=[Track("Beat", False), voice], return_tracks=[], file_path=str(folder / "x.als")); s = live.jamkey.__new__(live.jamkey); Surface.__init__(s, song)
    s._set_key(8, "minor", "fr"); assert [p.str_for_value(p.value) for p in voice.devices[0].parameters] == ["G#", "Minor"] and (song.root_note, song.scale_name) == (8, "Minor")  # Live's own values don't change
    s._set_key(None, "chromatic", "fr"); s._set_key(8, "major"); assert shown == ["jamkey\u00a0: Sol♯ mineur sur 1 voix", "jamkey\u00a0: Chromatique sur 1 voix", "jamkey: G♯ Major on 1 voice"], shown
    plan = {"set": "x.als", "size": 3, "title": "Dark", "key": {"root": 5, "mode": "minor"}, "bpm": 90, "beat": "b.wav", "beatSeconds": 60, "clips": [{"file": "a.wav", "singer": "Nova", "take": n, "at": 0} for n in (1, 2)], "lang": "fr"}
    def fill(language, mac="en"): (folder / "jamkey.json").write_text(json.dumps({**plan, "lang": language})); live.mac_language = lambda: mac; shown.clear(); list(s._fill()); return shown
    assert fill("fr") == ["jamkey ajoute la prod et les voix…", "jamkey\u00a0: Fa mineur sur 1 voix", "jamkey\u00a0: Dark, 3 clips. Enregistre le set pour le garder."] and [t.name for t in voice.lanes] == ["Prise 1", "Prise 2"], shown
    jam, plan["clips"] = plan["clips"], []; assert fill("fr")[::2] == ["jamkey ajoute la prod…", "jamkey\u00a0: Dark. Enregistre le set pour le garder."], shown; plan["clips"] = jam  # a beat alone
    assert fill("en", "fr")[0].startswith("jamkey is") and fill(None, "fr")[0].startswith("jamkey ajoute") and voice.made[-1].name == "Prise 2"

def test_translate():
    a = {"problem": lang.say("Can't write in {folder}", folder="~/{x}"), "n": 1, "list": [lang.say("Key: {key}", key=lang.say("{note} Minor", note="G#")), "Choose", None]}
    assert a["problem"] == "Can't write in ~/{x}" and lang.translate(a, "en") is a
    assert lang.translate(a, "fr") == {"problem": "Impossible d'écrire dans ~/{x}", "n": 1, "list": ["Tonalité\u00a0: Sol♯ mineur", "Choose", None]}  # only what jamkey says
    assert [lang.translate(lang.say("BPM: {bpm}", bpm=x), y) for x in (142.5, 140) for y in ("en", "fr")] == ["BPM: 142.5", "BPM\u00a0: 142,5", "BPM: 140", "BPM\u00a0: 140"]
    assert lang.translate(lang.recognize("Connect Micro d’été {1} to record, or choose another mic in jamkey's settings on the Mac"), "fr") == "Connecte Micro d’été {1} pour enregistrer, ou choisis un autre micro dans les réglages de jamkey sur le Mac" and lang.recognize("?") == "?"
    assert [lang.wanted(x) for x in ({}, {"lang": "fr"}, {"lang": "en"}, {"lang": "de"}, {"lang": ["fr"]}, [])] == ["en", "fr", "en", "en", "en", "en"]

def test_notes():
    """C, D# and Bb are Do, Ré♯ and Si♭ in French, the same way in the three places that say them."""
    import keyparse, shutil, subprocess
    want = {"C": "Do", "C#": "Do♯", "D#": "Ré♯", "E": "Mi", "F": "Fa", "Gb": "Sol♭", "A": "La", "Bb": "Si♭", "B": "Si"}
    assert {n: lang.translate(keyparse.name({"root": 0, "mode": "minor", "note": n}), "fr") for n in want} == {n: f"{fr} mineur" for n, fr in want.items()}
    if not shutil.which("node"): return print("skipped in Chrome's part: no node")
    code = "const chrome = { i18n: { getUILanguage: () => 'fr' }, storage: { local: { get: async () => ({ lang: 'fr' }) }, onChanged: { addListener() {} } } };" + "".join((ROOT / "extension" / f).read_text() for f in ("lang.js", "shared.js"))
    code += f"; console.log(JSON.stringify({json.dumps(list(want))}.map((note) => [keyName({{ root: 0, mode: 'major', note }}), keyName({{ root: 0, mode: 'major', note }}, 'en')])))"
    assert json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout) == [[f"{fr} majeur", f"{keyparse.name({'root': 0, 'mode': 'major', 'note': n})}"] for n, fr in want.items()]
    assert [keyparse.name({"root": 10, "mode": "major", **x}) for x in ({}, {"note": "Bb"})] == ["A♯ Major", "B♭ Major"]

def test_two_readers():
    r = Rig(48710, JAMKEY_FAKE_MISSING="1").helper(); both = lambda path, **b: [r.post(path, **b, lang=x) for x in ("fr", "en")] + [r.post(path, **b)]
    assert [s["recordProblem"] for s in (r.post("/record", on=True, lang="fr"), *both("/status"))] == [*["Branche une carte son pour enregistrer, ou choisis un micro dans les réglages de jamkey sur le Mac"] * 2, *["Plug in a sound card to record, or choose a mic in jamkey's settings on the Mac"] * 2]  # said by another process
    assert [s["problem"] for s in both("/wave", jam="x", id=A)] == ["Cette jam n'est plus là", *["This jam isn't there any more"] * 2]
    r.p.terminate(); r = Rig(48720); (r.tmp / "jams").rmdir(); (r.tmp / "jams").write_text(""); r.helper(); r.post("/record", on=True, lang="en")
    assert [s["recordProblem"] for s in both("/settings")][:2] == [f"Impossible d'écrire dans {r.tmp}/jams", f"Couldn't write in {r.tmp}/jams"]
    r.post("/play", id=A, title="Type beat", description="Key: F minor", lang="fr"); assert r.got[-1] == {"root": 5, "mode": "minor", "lang": "fr"}, r.got  # for Live's own message
    r.post("/choose", id=A, root=1, mode="minor", lang="en"); assert r.got[-1] == {"root": 1, "mode": "minor"}; r.p.terminate()

def test_folder_dialog():
    locked = pathlib.Path(tempfile.mkdtemp()); locked.chmod(0o500); r = Rig(48730, JAMKEY_FAKE_CHOICE=f'echo "{locked}"').helper(); r.post("/folder", which="jams", lang="fr")
    while (s := r.post("/settings", lang="fr"))["choosing"]: time.sleep(.1)
    assert s["problem"] == f"Impossible d'écrire dans {locked}" and r.post("/settings")["problem"] == f"Can't write in {locked}"; r.p.terminate()

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
