"""Which card records, and which of its inputs, with pretend cards. No sound, no internet. Listing the real ones records nothing."""
import json, os, pathlib, subprocess, sys, tempfile, threading, time, urllib.error
os.environ["JAMKEY_SETTINGS"] = tempfile.mkdtemp() + "/settings.json"
from test_jam import Rig, read, ROOT
import numpy as np
import cards, fake_card, jamlog, settings
card = lambda name, inputs, card=True, **more: {"name": name, "inputs": inputs, "card": card, **more}
SCARLETT, VOLT, SMALL, MAC, PHONE = fake_card.SCARLETT, card("Volt 476", 6, loopback=5), card("UMC22", 2), card("MacBook Pro Microphone", 1, False), card("iPhone Microphone", 1, False)

def with_cards(port, *found, **env):
    r = Rig(port, **env); r.cards = r.tmp / "cards.json"; r.env["JAMKEY_FAKE_CARDS"] = str(r.cards); r.plug = lambda *found: r.cards.write_text(json.dumps(found)); r.plug(*found); return r.helper()

def jam(r, seconds=1):
    s = r.post("/record", on=True); assert s["recording"], s["recordProblem"]
    time.sleep(seconds); r.post("/record", on=False); return r.jams()[-1]

def plays(path, rate, by=1):
    """Whether this file has the fake card's sound from end to end, this many times quieter."""
    x = read(path, rate); want = fake_card.NOISE // by; k = next(k for k in np.flatnonzero(want == x[0, 0]) if np.array_equal(x[:64, 0], want[(k + np.arange(64)) % len(want)]))
    return len(x) > rate / 2 and all(np.array_equal(c, want[(k + np.arange(len(x))) % len(want)]) for c in x.T)

def test_the_right_card():
    pick = lambda *found: (c := cards.pick(found)) and c["name"]
    assert pick(MAC, SMALL, SCARLETT, VOLT) == SCARLETT["name"] and pick(MAC, SMALL, VOLT, PHONE) == "Volt 476" and pick(SMALL) == "UMC22" and pick(MAC, PHONE) is pick() is None and "Plug in" in cards.missing()
    settings.save(card="iPhone Microphone"); assert pick(SCARLETT, PHONE) == "iPhone Microphone" and pick(SCARLETT, MAC) is None and cards.missing().startswith("Connect iPhone Microphone to record"); settings.save(card=None)

def test_the_inputs():
    """What Focusrite's guides say, and what the user says about the others."""
    for name, inputs, want in (("Scarlett 2i2 4th Gen", 4, (1, 3)), ("Scarlett 2i2 USB", 2, (1, None)), ("Scarlett Solo 4th Gen", 4, (2, 3)), ("Scarlett Solo USB", 2, (1, None)), ("Scarlett 4i4 4th Gen", 6, (1, 5)), ("Scarlett 4i4 USB", 4, (1, None)),
                               ("Scarlett 18i8 USB", 20, (1, 11)), ("Scarlett 18i8 USB", 18, (1, None)), ("Scarlett 18i20 USB", 20, (1, 9)), ("Scarlett 18i20 USB", 18, (1, None)), ("Scarlett 18i20 4th Gen", 10, (1, 9)), ("Vocaster One USB", 10, (5, 7)), ("Volt 476", 6, (1, None))):
        assert cards.layout(card(name, inputs)) == want, (name, inputs, cards.layout(card(name, inputs)))
    assert cards.pairs(VOLT, 1) == [3, 5] and cards.pairs(VOLT, 4) == [1, 5] and cards.pairs(SMALL, 1) == cards.pairs(MAC, 1) == [] and cards.pairs(card("Mic + BlackHole", 3), 1) == [2]
    for about, want in (({"mic": 2, "loopback": 5}, (2, 5)), ({"mic": 5, "loopback": 5}, (5, None)), ({"loopback": 9}, (1, None)), ({"mic": "2", "loopback": []}, (1, None)), ({"mic": -1}, (1, None)), (3, (1, None))):
        settings.save(inputs={"Volt 476": about}); assert cards.layout(VOLT) == want, about
    settings.save(inputs=[]); assert cards.layout(VOLT) == (1, None); settings.save(inputs={SCARLETT["name"]: {"mic": 2, "loopback": 1}}); assert cards.layout(SCARLETT) == (2, 3); settings.save(inputs=None)

def test_the_sheet():
    r = with_cards(49100, SCARLETT, MAC); ask = lambda **b: r.post("/card", **b)
    assert ask() == {"card": None, "cards": [SCARLETT["name"], MAC["name"]], "using": SCARLETT["name"], "mic": 1, "loopback": 3, "mics": [1, 2], "loopbacks": []}, ask()  # it needs no setup
    r.plug(VOLT, MAC); a = ask(); assert (a["using"], a["mics"], a["loopback"], a["loopbacks"]) == ("Volt 476", [1, 2, 3, 4, 5, 6], None, [3, 5]), a
    ask(of="Volt 476", loopback=5); a = ask(of="Volt 476", mic=2); assert (a["mic"], a["mics"], a["loopback"]) == (2, [1, 2, 3, 4], 5), a; assert ask(of=MAC["name"], mic=1)["mic"] == 2  # unplugged meanwhile
    assert ask(card=MAC["name"])["mics"] == [1]; r.plug(VOLT); a = ask(); assert (a["card"], a["using"], a["mics"], a["loopbacks"]) == (MAC["name"], None, [], []) and ask(card=MAC["name"]) == a
    a = ask(card=None); assert (a["using"], a["mic"], a["loopback"]) == ("Volt 476", 2, 5); assert ask(of="Volt 476", loopback=None)["loopback"] is None
    for bad in (dict(card="Nope"), dict(card=3), dict(of="Volt 476", mic="2"), dict(of="Volt 476", mic=[2])):
        try: ask(**bad); raise AssertionError(bad)
        except urllib.error.HTTPError as e: assert e.code == 400
    assert ask()["mic"] == 2; r.p.terminate()

def test_other_cards():
    """Any number of inputs, at the card's own rate."""
    def one(port, found, rate, mic, loopback):
        r = with_cards(port, {**found, "rate": rate}); r.post("/card", of=found["name"], mic=mic, loopback=loopback); j = jam(r, 2); e = jamlog.read(j); r.p.terminate()
        assert (e[0]["device"], e[0]["rate"], (j / "heard.wav").exists()) == (found["name"], rate, bool(loopback)) and plays(j / "voice.wav", rate, 100 * mic) and (not loopback or plays(j / "heard.wav", rate)) and "Jam of" in (j / "prods.txt").read_text()
    for x in ((49110, SMALL, 44100, 2, None), (49120, VOLT, 88200, 2, 5), (49130, VOLT, 96000, 4, None), (49140, card("Big", 20, loopback=11), 192000, 8, 11), (49150, SCARLETT, 48000, 1, 3)): one(*x)

def test_nothing_quietly():
    """The Mac's own mic only if it's chosen. A change made during a recording is for the next one."""
    r = with_cards(49160, MAC, PHONE); s = r.rec("/record", on=True); assert s["recording"] is None and s["recordProblem"].startswith("Plug in a sound card") and not r.jams(), s
    r.post("/card", card=MAC["name"]); j = jam(r); assert jamlog.read(j)[0]["device"] == MAC["name"] and plays(j / "voice.wav", 48000, 100) and not (j / "heard.wav").exists()
    r.plug(SCARLETT, PHONE); s = r.rec("/record", on=True, lang="fr"); assert s["recording"] is None and s["recordProblem"].startswith("Connecte MacBook Pro Microphone pour") and len(r.jams()) == 1, s
    r.post("/card", card=None); r.post("/record", on=True); r.post("/card", card=PHONE["name"]); r.post("/card", card=None); r.post("/card", of=SCARLETT["name"], mic=2); time.sleep(1); r.post("/record", on=False); first = r.jams()[-1]
    assert jamlog.read(first)[0]["device"] == SCARLETT["name"] and plays(first / "voice.wav", 48000, 100) and plays(jam(r) / "voice.wav", 48000, 200)
    r.post("/card", of=SCARLETT["name"], mic=9); assert r.rec("/record", on=True)["recordProblem"] == "The sound card couldn't be opened" and 9 in r.post("/card")["mics"]; r.p.terminate()  # fewer inputs than before, at a higher rate

def test_the_real_list():
    """Core Audio's list, without a microphone's permission: the same names and inputs as PortAudio's, which records."""
    import sounddevice as sd
    env = {k: v for k, v in os.environ.items() if k != "JAMKEY_FAKE_CARD"}; found = json.loads(subprocess.run([sys.executable, str(ROOT / "helper/cards.py")], env=env, capture_output=True, text=True, check=True).stdout)
    assert [(c["name"], c["inputs"]) for c in found] == [(d["name"], d["max_input_channels"]) for d in sd.query_devices() if d["max_input_channels"]] and not any(c["card"] for c in found if "MacBook" in c["name"]), found

if __name__ == "__main__":
    failed = []
    def run(n, f):
        try: f(); print("ok  ", n)
        except Exception as e: failed.append(n); print("FAIL", n, repr(e)[:600])
    tests = [x for x in list(globals().items()) if x[0].startswith("test_")]; [run(*x) for x in tests[:2]]  # these two share the settings
    ts = [threading.Thread(target=run, args=x) for x in tests[2:]]; [t.start() for t in ts]; [t.join() for t in ts]; sys.exit(bool(failed))
