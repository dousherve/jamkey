"""Read the key and BPM a beatmaker wrote in a YouTube title or description."""
import re

from lang import say

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_SEMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_FR = {"do": "C", "ré": "D", "re": "D", "mi": "E", "fa": "F", "sol": "G", "la": "A", "si": "B"}

_ACC = r"(?:[\s\-]?(?P<acc>#|♯|♭|(?i:sharp|flat|dièse|bémol))|(?P<flat>b))?"
_WORD = r"(?P<mode>(?i:minor|major|mineur|majeur|min|maj))"
_L, _R = r"(?<![A-Za-z0-9#♯♭'’])", r"(?![A-Za-z#♯♭'’])"
_LABEL = r"(?i:\b(?:key|scale|tonalit[ée]|gamme|clé))(?i:\s+(?:and|&)\s+bpm)?[^A-Za-z\n]{0,14}"

# "Key: F#m", "KEY - Bb M", "BPM and KEY: 176 D Major"
_LABELLED = re.compile(_LABEL + r"(?P<note>[A-Ga-g])" + _ACC + r"[\s\-]?(?P<mode>(?i:minor|major|mineur|majeur|min|maj)|m|M)" + _R)
# "85 bpm C minor", "D#Major"
_SPELLED = re.compile(_L + r"(?P<note>[A-Ga-g])" + _ACC + r"[\s\-]?" + _WORD + _R)
# "140 BPM / F#m": too short to trust without a BPM on the same line
_SHORT = re.compile(_L + r"(?P<note>[A-G])" + _ACC + r"(?P<mode>m)" + _R)
# "133 / G#m", "G#m - 133": a bare pair, trusted only when it stands alone or between separators
_NUM, _MODE = r"(?P<bpm>\d{2,3}(?:[.,]\d)?)", r"(?P<mode>(?i:minor|major|mineur|majeur|min|maj)|m)"
_NOTE, _SEP = r"(?P<note>[A-G])" + _ACC + r"[ \-]?" + _MODE, r"\s*[/|,•·\-–—]?\s*"
_START, _END = r"(?:^|[\[(|/•~])[^\w\[(|/•~#]*", r"\s*(?:[\])|/•~]|[^\w#♯♭]*$)"
_PAIRS = [re.compile(_START + a + _SEP + b + _END) for a, b in ((_NUM, _NOTE), (_NOTE, _NUM))]
_FRENCH = re.compile(r"(?i)(?<!\w)(?P<fr>do|ré|re|mi|fa|sol|la|si)\s?(?P<acc>#|♯|♭|dièse|bémol)?\s(?P<mode>mineur|majeur)\b")
_BPM = re.compile(r"(?i)(?<![\d.])(\d{2,3}(?:[.,]\d{1,2}(?!\d))?)(?:[.,]\d+)?\s*bpm\b|\b(?:bpm|tempo)\b(?:\s+(?:and|&)\s+key)?[^A-Za-z0-9\n]{0,8}(\d{2,3}(?:[.,]\d{1,2}(?!\d))?)(?!\d)")
_BEAT = re.compile(r"(?i)\btype\s*beat|\binstru(?:mental)?s?\b|\b(?:free|rap|trap|drill)\s+beat|\briddim\b|\bbeat\s+(?:instrumental|rap)|\bprod(?:\.|\s+by)")


def _key(m):
    g = m.groupdict()
    note = _FR[g["fr"].lower()] if g.get("fr") else g["note"].upper()
    acc = (g.get("acc") or "").lower()
    shift = 1 if acc in ("#", "♯", "sharp", "dièse") else -1 if acc in ("♭", "flat", "bémol") or g.get("flat") else 0
    mode = g["mode"]
    minor = mode == "m" or (mode != "M" and mode.lower().startswith("min"))
    root = (_SEMI[note] + shift) % 12
    written = note + {1: "#", -1: "b", 0: ""}[shift]
    # A# and Bb are the same note for AutoTune, but we show the one that was written.
    return {"root": root, "mode": "minor" if minor else "major", **({"note": written} if written != NAMES[root] else {})}


def _article(m, line):
    """True when "a major"/"a min" is probably English ("a major label"), not the key of A."""
    if m["note"] not in "aA" or m.groupdict().get("acc") or m.groupdict().get("flat"):
        return False
    rest = line[m.end():].strip()
    return not (_BPM.search(line) or not rest or rest[0] in "|)]-–/,•")


def _word(m, line):
    """True when "Am" or "Dm" is English, not a key: "I Am", "Who Am I", "Dm me for beats"."""
    before, after = line[:m.start()], line[m.end():]
    if m["note"] == "D" and not m["acc"] and not m["flat"]:
        return bool(re.search(r"(?i)\bmy\s+$", before) or re.match(r"(?i)\s+(?:me|us|for|to|on|if|my)\b|\s*@", after))
    if m["note"] != "A" or m["acc"] or m["flat"]:
        return False
    # Some write | as a capital i: "140 BPM I Am I Free".
    if re.search(r"(?i)(?:\d|\bbpm)\s+I\s+$", before) and re.match(r"\s*(?:$|I\b|\d|[^\w\s\"”'’])", after):
        return False
    return bool(re.search(r"(?i)\b(?:I|who|what|where|how|why|when)\W+$", before) or re.match(r"\s+I\b(?!\s+\d)", after))


def _bpm(text):
    """142 or 142.5: whole when it is."""
    bpm = float(text.replace(",", "."))
    return int(bpm) if bpm.is_integer() else bpm


def _pair(line):
    for pattern in _PAIRS:
        for m in pattern.finditer(line):
            if 50 <= _bpm(m["bpm"]) <= 220:
                return m
    return None


def parse_key(title, description=""):
    lines = [title] + description.split("\n")
    for line in lines:
        if m := _LABELLED.search(line):
            return _key(m)
    for line in lines:
        for m in _SPELLED.finditer(line):
            if not _article(m, line):
                return _key(m)
        if m := _FRENCH.search(line):
            return _key(m)
    for line in lines:
        for m in _SHORT.finditer(line) if _BPM.search(line) else ():
            if not _word(m, line):
                return _key(m)
        if m := _pair(line):
            return _key(m)
    return None


def parse_bpm(title, description=""):
    for m in _BPM.finditer(title + "\n" + description):
        bpm = _bpm(m[1] or m[2])
        if 50 <= bpm <= 220:
            return bpm
    for line in [title] + description.split("\n"):
        if m := _pair(line):
            return _bpm(m["bpm"])
    return None


def looks_like_beat(title, description=""):
    return bool(_BEAT.search(title)) or parse_key(title, description) is not None


def name(key):
    return say("{note} Minor" if key["mode"] == "minor" else "{note} Major", note=key.get("note") or NAMES[key["root"]])
