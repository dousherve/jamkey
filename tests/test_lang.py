"""Every text has its French, with the same values in it, and each reader gets their own language. No internet, no Ableton."""
import ast, os, pathlib, re, tempfile, time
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

def test_translate():
    a = {"problem": lang.say("Can't write in {folder}", folder="~/{x}"), "n": 1, "list": [lang.say("Key: {key}", key=lang.say("{note} Minor", note="G#")), "Choose", None]}
    assert a["problem"] == "Can't write in ~/{x}" and lang.translate(a, "en") is a
    assert lang.translate(a, "fr") == {"problem": "Impossible d'écrire dans ~/{x}", "n": 1, "list": ["Tonalité\u00a0: G# mineur", "Choose", None]}  # only what jamkey says
    assert lang.translate(lang.recognize("Plug in the Scarlett to record"), "fr") == "Branche la Scarlett pour enregistrer" and lang.recognize("?") == "?"
    assert [lang.wanted(x) for x in ({}, {"lang": "fr"}, {"lang": "en"}, {"lang": "de"}, {"lang": ["fr"]}, [])] == ["en", "fr", "en", "en", "en", "en"]

def test_two_readers():
    r = Rig(48710, JAMKEY_FAKE_MISSING="1").helper(); both = lambda path, **b: [r.post(path, **b, lang=x) for x in ("fr", "en")] + [r.post(path, **b)]
    assert [s["recordProblem"] for s in (r.post("/record", on=True, lang="fr"), *both("/status"))] == ["Branche la Scarlett pour enregistrer", "Branche la Scarlett pour enregistrer", *["Plug in the Scarlett to record"] * 2]  # said by another process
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
