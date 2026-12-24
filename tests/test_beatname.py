import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "helper"))
from beatname import guess

def check(cases):
    for title, want, *author in cases:
        got = guess(title, *author)
        assert got == want, f"{title}: {got!r}, not {want!r}"

def test_quoted():
    check([
        ('(FREE) R&B Type Beat - "Falling"', "Falling", "Delayyy - Zxru"),
        ("[FREE] ''LA NOTTE'' ITALIAN SAMPLE TYPE BEAT.", "LA NOTTE"),
        ('(FREE) Sade x Erykah Badu x Neo Soul Type Beat "Carress" | Sade Type Beat', "Carress"),
        ('J COLE TYPE BEAT - "WRITERS BLOCK PT. 3"', "WRITERS BLOCK PT. 3"),
        ('[FREE] Khali | Piano/Voix type beat - "Que des mensonges"', "Que des mensonges"),
        ('[FREE] Josman x Khali Type Beat - "Plus les mêmes" (Interlude)', "Plus les mêmes"),
        ('[FREE] Yvnnis x Bushi type beat ~ "Jusqu\'au bout du monde"', "Jusqu'au bout du monde"),
        ("(FREE) FUTURE TYPE BEAT - ''WHAT'S NEXT''", "WHAT'S NEXT"),
        ("(FREE) Saïf X Zamdane X Hamza Type Beat - “Ces fantômes”", "Ces fantômes"),
        ("FREE Orelsan X Georgio Guitare Type Beat «Meilleur»", "Meilleur"),
        ("Ninho x Werenoi Type Beat Trap Sombre 'Transfert' | Instru Rap/Trap Banger 2024", "Transfert"),
        ("(FREE) NeS & Gen Type Beat - ‘enfant du soleil’", "enfant du soleil"),
        ("(Sold) “El Respeto'' Beat De Rap Malianteo Instrumental 2020", "El Respeto"),
        ("Sdm X Werenoi X Le Crime Type Beat ＂Richard Mille＂ Instru Rap 2026", "Richard Mille"),
        ("[FREE / フリートラック] Memphis Type Beat「GONG」Dark Trap Freestyle  Prod.HANEDA", "GONG"),
        ("'FREE' R&B Afrobeat x Tems Type Beat ~ Somebody's Daughter", "Somebody's Daughter"),
        ("[FREE] FROSTI X SITEK ''BIZNES'' TYPE BEAT 2026", "BIZNES"),
        ('Kendrick Lamar "GNX" Type Beat - black and blue', "black and blue"),  # GNX is an album
        # a style, a year, a key or "free" between quotes is a name
        ('ALPHA WANN x NEKFEU TYPE BEAT - "1995"', "1995"),
        ('[FREE] Dancehall Type Beat - "RAGE" Trap Dancehall Type Beat', "RAGE"),
        ('J COLE TYPE BEAT - "SET ME FREE"', "SET ME FREE"),
        ('Drake Type Beat - "X Factor"', "X Factor"),
        ('[FREE FOR PROFIT] "44" - Drill Beat [140 BPM/C-Minor]', "44"),
    ])

def test_after_a_dash():
    check([
        ("(FREE) nekfeu x luv resval type beat - irréel", "irréel", "saccharose"),
        ("[FREE] TRAVIS SCOTT TYPE BEAT - DUMBO", "DUMBO"),
        ("Josman Type Beat ~ Perte de temps | Instru rap", "Perte de temps"),
        ("(FREE) DESTROY LONELY X KEN CARSON TYPE BEAT 2026-BAND 140 bpm C min (Prod. by Someone)", "BAND"),
        ("Free J.Cole x Kendrick Lamar x Logic Type Beat | Stop", "Stop"),
        ("(FREE) LAYLOW TYPE BEAT\\ ÉGOÏSME", "ÉGOÏSME"),
        ("(free) sade x brent faiyaz type beat 2026 // diamonds.", "diamonds"),
        ("[Free] frank ocean x piano interlude type beat - do you still love me?", "do you still love me?"),
        ("[free] bushi type beat - 999 jours", "999 jours"),
        ("[FREE] Freeze Corleone Type Beat - 667 - Instru Trap Hard Sombre 2021", "667"),
        ("Future Type beat - Free Them (140 Bpm, C#Minor)", "Free Them"),
        ("Drake Type Beat - Heart Beat", "Heart Beat"),
        ("Josman Type Beat - DARK", "DARK"),
        ("[FREE] Juice WRLD x Guitar Type Beat - 𝓙𝓾𝓵𝓲𝓮𝓽 | Love Melodic Trap Beat", "Juliet"),
        ("*FREE* madk1d + OG Buda Type Beat - Поцелуй (prod. Wellfore)", "Поцелуй"),
        ("[무료비트] 이센스 X 오이글리 X 노윤하 타입 트랩 비트 l Back l", "Back"),
        ("Free Griselda Type Beat Relic", "Relic"),  # with nothing between
    ])

def test_before_the_beat():
    check([
        ("PLOT TWIST ~ Nes type beat", "PLOT TWIST"),
        ("[FREE] run away | LIL PEEP TYPE BEAT (prod born hero)", "run away"),
        ("(FREE) TOO ADVANCED - 90s Old School Boom Bap Beat | Freestyle Hip hop instrumental | Rap Type Beat", "TOO ADVANCED"),
        ("[FREE] My Hood - 2Pac Type Beat | Inspiring Melodic Beat | Sad Beat | Story Tell Beat", "My Hood"),
        ("A TI - BASE DE RAP / HIP HOP INSTRUMENTAL USO LIBRE (PROD BY LA LOQUERA 2020)", "A TI"),
    ])

def test_without_type_beat():
    check([
        ("Maes x Zz - MAUVE | Instru Rap", "MAUVE"),
        ("Instru Old School Kickage Guitare | Instrumental Rap Lourd - MIDI - Prod. By ACHPRODD", "MIDI"),
        ("DEEP TURKISH RAP BEAT INSTRUMENTAL ►HAYAT◄ - Prod by Sero", "HAYAT"),
        ("Dancehall Riddim Instrumental 2026 (TRUST NOBODY)", "TRUST NOBODY"),
    ])

def test_no_name():
    check([
        ("Drake x Future type beat 2026 | 140 BPM", "Drake x Future"),
        ("[FREE] 2012 Chief Keef x Young Chop x Chicago Drill Type Beat- 2025 (prod. matai)", "Chief Keef x Young Chop x Chicago Drill", "matai"),
        ("[FREE FOR PROFIT] CHUCKYY TYPE BEAT | FREE FOR PROFIT BEATS | HARD TYPE BEAT", "CHUCKYY"),
        ("Luv Resval type beat (TRAP) [FREE FOR PROFIT]", "Luv Resval"),
        ("(FREE) Drake Type Beat - Boom Bap", "Drake"),
        ("Drake Type Beat - 140", "Drake"), ("Drake Type Beat BPM 142.5", "Drake"),
        ("[FREE] MOND TYPE BEAT | موند تايب بيت", "MOND"),
        ("[FREE] Marwan Moussa Type Beat (Trap Sha3by) | مروان موسى تايب بيت", "Marwan Moussa", "marwan"),
        ("BASE REGGAETON USO LIBRE 2024 - Pista Reggaeton Instrumental Beat Uso Libre", "REGGAETON"),
        ("[FREE FOR PROFIT] HARD TRAP BEAT | FREE FOR PROFIT BEATS", "HARD TRAP"),
        # the producer is not the name
        ("[FREE] Amapiano Instrumental | Amapiano Type Beat (Aylonbeats)", "Amapiano", "Aylon Beats"),
        ("Yeat type beat | 140BPM | C minor | LaidBackCody", "Yeat", "Cody"),
    ])

def test_never_empty():
    for title in ("", "  ", "🔥🔥", '""', "FREE", "[FREE] TYPE BEAT 2026", "(prod. by me)", "140 BPM", "x" * 300, " - | ~ ()"):
        assert 0 < len(guess(title)) <= 80, title

if __name__ == "__main__":
    failed = []
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("ok  ", n)
            except AssertionError as e: failed.append(n); print("FAIL", n, e)
    sys.exit(bool(failed))
