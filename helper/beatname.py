"""Find a beat's own name in its YouTube title: '(FREE) R&B Type Beat - "Falling"' -> 'Falling'."""
import re

import keyparse

_BEAT = re.compile(r"(?i)\btype[\s-]*beats?\b|\binstru(?:mentale?)?s?\b|\b(?:free|rap|trap|drill|hip[\s-]?hop|r&b)\s+beats?\b|\bbeats?$")
_CLUTTER = re.compile(r"""(?ix)
    \bfree\s*(?:for\s+(?:non[\s-]*)?profits?|(?:to\s+)?use|download|dl)\b | \b(?:royalty|copyright)[\s-]*free\b | \bfree(?:style)?\b |
    \bfor\s+(?:non[\s-]*)?profit\b | \bfor\s+sale\b | \bsold\b | \bgratuite?\b | \blibre\s+de\s+droits?\b | \bno\s+copyright\b |
    \bprod(?:uced)?\b\.?(?:\s*by\b)?.* | \b(?:19|20)\d\d\b | \#\w+ | \b\d{2,3}(?:[.,]\d+)?\s*bpm\b | \bbpm\s*:?\s*\d{2,3}\b""")
_QUOTED = re.compile(r'"\s*([^"]*\w[^"]*?)\s*"')
_SPLIT = re.compile(r"\s+[-–—]+\s*|(?<=\w)[-–—]+\s+|\s*(?:[|~•·()\[\]【】{}]|//)\s*")


def _tidy(text):
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200b-\u200f]", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" -–—_|~•·,;:/+*\"")
    return text[:-1] if re.search(r"[^.]\.$", text) and text.count(".") == 1 else text


def _strip(text):
    """The text without what says nothing about the beat."""
    for pattern in (keyparse._LABELLED, keyparse._SPELLED, _CLUTTER):
        text = pattern.sub(" ", text)
    return _tidy(text)


def guess(title, author=""):
    text = re.sub(r"[“”„‟«»″]|''|‘‘|’’|``", '"', title)
    text = re.sub(r"(?<!\w)['‘’](?=\w)([^\"]+?)['’](?!\w)", r'"\1"', text)
    for quoted in _QUOTED.findall(text):
        if not _BEAT.search(quoted) and _strip(quoted):
            return _tidy(quoted)[:80]

    parts = [p for p in _SPLIT.split(text.replace('"', " ")) if p.strip()]
    beats = [i for i, p in enumerate(parts) if _BEAT.search(p)]
    known = {_tidy(author).lower()}
    names = [(i, _tidy(p)) for i, p in enumerate(parts) if i not in beats and _strip(p) == _tidy(p) != "" and _tidy(p).lower() not in known]
    for i, name in names:
        if beats and i > beats[0] and "," not in name:
            return name[:80]

    described = [_tidy(_BEAT.sub(" ", _strip(p))) for p in parts]
    return next((d for d in described if d), "") [:80] or _tidy(title)[:80] or "Beat"
