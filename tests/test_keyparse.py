import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "helper"))
import keyparse as k

KEYS = {
    "Key: G minor": "G Minor", "KEY: Dm": "D Minor", "🎹 Key: Bb M": "B♭ Major", "BPM and KEY: 176 D Major": "D Major",
    "► 144 BPM / C MIN": "C Minor", "108bpm, Amin": "A Minor", "🎵 146bpm; D#min": "D♯ Minor", "KEY: C-minor": "C Minor",
    "KEY - Fminor": "F Minor", "KEY: D#Major": "D♯ Major", "BPM 144 key AbMin": "A♭ Minor", "BPM: 93 | Key: Ebm": "E♭ Minor",
    "85 bpm C minor": "C Minor", "🎵 KEY - G♯m": "G♯ Minor", "bpm: 143 key: e minor": "E Minor", "140 BPM / F#m": "F♯ Minor",
    "Tonalité : Do# mineur": "C♯ Minor", "La mineur 140 bpm": "A Minor", "Key: C flat major": "C♭ Major", "[A Minor] sad beat | A Minor": "A Minor",
    "Key: B minor": "B Minor", "Key: Am": "A Minor", "120 bpm A major": "A Major", "Bb minor": "B♭ Minor",
    "Key: A-Flat-min": "A♭ Minor", "133 / G#m": "G♯ Minor", "G#m - 133": "G♯ Minor", "🎹 140 | Bbm": "B♭ Minor", "Collab with someone // 150 / Bbm": "B♭ Minor", "Si bémol mineur": "B♭ Minor", "150 / A#m": "A♯ Minor", "Sad Type Beat [150 Em]": "E Minor",
    "Sad Type Beat 140 BPM Am": "A Minor", "[FREE] Drake Type Beat | Am | 140 BPM": "A Minor", "Dm 92 BPM": "D Minor", "140 BPM / Dm - free for profit": "D Minor", "Type Beat I 140 BPM I Am": "A Minor", "Type Beat I 140 BPM I Am I Free": "A Minor",
    "I Am Legend Type Beat | 140 BPM | Am": "A Minor", "Who Am I - 140 BPM Dm": "D Minor", "Dm me for beats | 140 BPM | F#m": "F♯ Minor", "140 BPM Abm": "A♭ Minor", "Am 140 BPM": "A Minor", "Sad Type Beat in Am 140 BPM": "A Minor", "142.5 / G#m": "G♯ Minor",
}
NOT_KEYS = ["This is a major label", "WE HAVE A MAJOR HIT", "I Am Legend type beat", "2AM in Flint", '[FREE] Drill Type Beat "KEY" x UK Drill',
            "Key and BPM are listed on my beatstore", "in a minor way", "BPM: 140", "Email me: prod@gmail.com", "a min or two", "Key: C", "Am I wrong?",
            "Top 100 / Dm me for beats", "01:26 - Em", "24 / Em", "Beat 133 Dm for leases", "133 / G#", "500 / Am",
            "[FREE] Playboi Carti I Am Music Type Beat | 150 BPM", '"Who Am I" Drake Type Beat 140 BPM', "Dm me for exclusive rights, 140 BPM", '"I Am" Type Beat 140 BPM', "Am I Wrong Type Beat 140 BPM", "Where Am I | 140 BPM", "What I Am (140 BPM)", "140 BPM, Dm for leases", "140 BPM - Dm @someone", "My Dm is open, 140 BPM",
            "$59.99 | Am"]
BPM = {"BPM and KEY: 176 D Major": 176, "108bpm, Amin": 108, "TEMPO - 100BPM": 100, "🎵 BPM - 162": 162, "BPM : 114": 114, "2026 beats": None, "320 kbps, bpm 95": 95,
       "133 / G#m": 133, "G#m / 133": 133, "140 | F# minor": 140, "BPM 90\n133 / G#m": 90, "01:26 Couplet": None,
       "142.5 BPM": 142.5, "BPM: 92,5": 92.5, "BPM 142.25": 142.25, "142.0 BPM": 142, "142.5 / G#m": 142.5, "G#m - 142,5": 142.5, "BPM: 140, 4/4": 140, "BPM: 140.": 140, "90,180 BPM": 90, "bpm: 140,150": 140}

def test_keys():
    for text, want in KEYS.items():
        got = k.parse_key("", text)
        assert got and k.name(got) == want, (text, got)

def test_not_keys():
    for text in NOT_KEYS:
        assert k.parse_key("", text) is None, (text, k.parse_key("", text))

def test_bpm():
    for text, want in BPM.items():
        assert (got := k.parse_bpm("", text)) == want and type(got) is type(want), (text, got)

def test_beats():
    assert k.looks_like_beat("[FREE] Trap Type Beat - Rolex") and k.looks_like_beat("Maes x Zz - MAUVE | Instru Rap")
    assert not k.looks_like_beat("How to cook pasta", "Email: a@b.c") and not k.looks_like_beat("I Am Legend trailer")

def test_same_beats_in_chrome():
    js = (pathlib.Path(__file__).parent.parent / "extension/content.js").read_text()
    assert f"const BEAT = /{k._BEAT.pattern.removeprefix('(?i)')}/i;" in js

if __name__ == "__main__":
    failed = []
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("ok  ", n)
            except AssertionError as e: failed.append(n); print("FAIL", n, e)
    sys.exit(bool(failed))
