"""Find a beat's own name in its YouTube title: '(FREE) R&B Type Beat - "Falling"' -> 'Falling'."""
import re
import unicodedata

import keyparse

# "type beat" in every script, then everything that says "this part is about the beat"
_TYPE = r"\b(?:type[\s-]*beats?|beats?\s+type)\b|타입[^|]{0,15}?비트|タイプ\s*ビート|(?:تايب|تيب)\s*بيت|\bтайп[\s-]*бит\w*"
_BEAT = re.compile(rf"(?i){_TYPE}|\binstru(?:mental\w*|s)?\b|\b(?:base|pista|beat)\s+(?:de|rap|trap)\b|\b(?:минус|биты?)\b")
_BEAT_WORDS = re.compile(rf"(?i){_TYPE}|\binstru(?:mental\w*|s)?\b(?:\s+d[eu]\b)?|\b(?:base|pista)s?\s+(?:de\b)?|\bbeats?\b(?:\s+de\b)?|\bбиты?\b")
_TYPE = re.compile(f"(?i){_TYPE}")
_CLUTTER = re.compile(r"""(?ix)
    \b(?:100%\s*)?free\s*(?:for\s+(?:non[\s-]*)?profits?(?:\s+use)?|(?:to\s+)?use|download|dl)\b | \b(?:royalty|copyright)[\s-]*free\b | ^\W*free\W*$ |
    \bfree(?=\s+(?:\w+\s+)?(?:type|beat|trap|rap)) | (?:(?<=beat)|(?<=beats)|(?<=\b20\d\d))\s+free\b | \bfor\s+(?:non[\s-]*)?profit\b | \b(?:beats?\s+)?for\s+sale\b |
    ^\W*(?:(?:un)?sold|продан\w*)\W*$ | \bsold\s+as\b.* | \bvendido\b | \bsatildi\b | \bgratis\b | \bgratuite?\b | \b(?:musique\s+)?libre\s+de\s+droits?\b | \buso\s+libre\b | \bno\s+copyright\b |
    무료\s*비트 | フリー\s*(?:トラック|ビート) | \bбесплатн\w+ | \bflp\b |
    \bprod(?:uced|uction)?\b(?!\s+(?:qui|type))(?:\s*[.:]\s*|\s+)(?:by\b)?.* | \bprod(?:uced)?\s*by.* | ^\W*p\.\s.* | (?<!\w)@.* |
    \b(?:19|20)\d\d(?:\s*[-/]\s*(?:19|20)?\d\d)?\b(?!'?s) | \#\w+ | \b\d{2,3}(?:[.,]\d+)?\s*bpm\b | \bbpm\s*:?\s*\d{2,3}\b |
    (?<!\w)[A-G](?:[#♯♭b]|\s?(?:sharp|flat))?\s?(?:m|min|maj)(?!\w)(?=\W*$)""")
# A part made only of these describes the beat, unless it's in quotes
_GENRE = r"""hip|hop|hiphop|t?rap|trapsoul|drill|boom\s?bap|r\s?[&n]\s?b|jazz\w*|lo-?fi|afro\s?(?:beats?|trap|pop|swing)|amapiano|reggaeton|dancehall|jersey|plugg(?:nb)?|k-?pop|indie|g-?funk|
    hyperpop|grime|west\s?coast|east\s?coast|old\s?school|new\s?school|underground|sampled?|samples|beats?|freestyle|interlude|outro|intro|snippet|switch|types?|piano|voix|vocals?|guitare?|drums?|bpm"""
_MOOD = r"""afro|soul(?:ful)?|house|club|phonk|rage|cloud|emo|pop|rock|funk|gospel|ballade?|orchestra\w*|choir|garage|detroit|memphis|atlanta|brooklyn|bronx|uk|ny|old|new|school|\d\d'?s|\d{4}'?s|
    vintage|classic|alternative|experimental|ambient|cinematic|epic|melodi\w+|m[eé]lancoli\w+|triste|sad|dark|sombre|hard|chill|relax\w*|aggressive|agressif|emotional|smooth|deep|bouncy|banger|
    lourd|best|kickage|planant|dope|fire|love|romantico|viol[io]n|flute|strings|synth|bass|808|acoustic|no|hook|with|and|x|the|for|de|exclusive|french|fran[cç]ais\w*|italian|russian|turkish|türkçe|
    polish|indian|german|spanish|latin|arabic|oriental|balkan|japanese|korean|brazilian|african|greek|mexican|bollywood|asian|american|\d+"""
_STYLE = re.compile(rf"(?ix)\b(?:{_GENRE}|{_MOOD})\b")
_GENRE = re.compile(rf"(?ix)\b(?:{_GENRE})\b")

_EMOJI = "\U0001F000-\U0001FAFF\u2190-\u21FF\u2300-\u23FF\u2500-\u27BF\u2B00-\u2BFF"
_DASH = "-–—−~∼≁"
_SPLIT = re.compile(r"\s+[-–—−]+\s*|(?<=\w)[-–—−]+\s+|(?<=[Bb]eat)[-–—:]|(?<=BEAT)[-–—:]|(?<=\b20\d\d)[-–—](?=\D)|\s*[|｜ㅣ~∼≁•()\[\]【】{}\\" + _EMOJI + r"]+\s*|"
                    r"\s*//+\s*|\s+/\s*|/\s+|\s+(?:l|:)(?:\s+|$)|\s+I\s+(?=(?i:instru|type|free|rap|trap))")
_QUOTED = re.compile(r'"\s*([^"]*\w[^"]*?)\s*"')


def _tidy(text):
    text = re.sub(rf"[{_EMOJI}\uFE0F\u200b-\u200f\u202a-\u202e]", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" -–—_|~•·,;:/+*\"")
    text = re.sub(r"(?i)^[x×&+]\s+|\s+[x×&+]$", "", text)
    return text[:-1] if re.search(r"[^.]\.$", text) and text.count(".") == 1 else text


def _strip(text):
    """The text without what says nothing about the beat: FREE, BPM, key, year, producer."""
    for pattern in (keyparse._LABELLED, keyparse._SPELLED, _CLUTTER):
        text = pattern.sub(" ", text)
    return _tidy(text)


def _describe(text):
    return _tidy(_BEAT_WORDS.sub(" ", _strip(text)))


def _bare(text):
    """What is left once the style is gone too: an artist, or a name."""
    return re.sub(r"[\W_]+", "", _STYLE.sub(" ", _describe(text)))


def _letters(text):
    return re.sub(r"[\W_]|beat[sz]*|prod|music", "", text.lower())


def _find(title, author):
    text = "".join(unicodedata.normalize("NFKC", c) if c > "\U0001D3FF" else c for c in title)  # 𝐅𝐑𝐄𝐄
    text = re.sub(r"[“”„‟«»″¨＂「」『』]|''|‘‘|’’|``", '"', text)
    if text.count('"') < 2:
        text = re.sub(r"(?<!\w)['‘’](?=[\w\s*])([^\"]+?)['’](?!\w)", r'"\1"', text)
    text = re.sub(r"(?i)^\W*free\b\"?", " ", text)

    quoted = [m for m in _QUOTED.finditer(text) if not _TYPE.search(m[1]) and not re.search(r"(?i)\bfree\s+(?:for|dl|download|use)\b", m[1])]
    for m in quoted:
        # 'Kendrick Lamar "GNX" Type Beat - black and blue': that one is an album
        if not (re.search(r"\w\s*$", text[:m.start()]) and _TYPE.match(text[m.end():].lstrip())):
            return _tidy(m[1])

    # No quotes: cut the title into parts, and see which are about the beat
    text, parts, dashed, at = text.replace('"', " "), [], set(), 0
    for m in [*_SPLIT.finditer(text), None]:
        if _strip(part := text[at:m.start() if m else None]):
            if text[:at].rstrip()[-1:] in tuple(_DASH):
                dashed.add(len(parts))
            parts.append(part)
        at = m.end() if m else at
    beats = [i for i, p in enumerate(parts) if _BEAT.search(p)]
    beats += [i for i, p in enumerate(parts) if i < min(beats, default=99) and re.search(r"(?i)\bbeats?\W*$", p)]
    first, me = min(beats, default=-1), _letters(author or "")

    def is_author(part):
        them = _letters(re.sub(r"(?i)^\W*by\s", "", part))
        return bool(them) and (them in me or len(me) > 3 and me in them and " " not in part.strip())

    ours = [i for i, p in enumerate(parts) if not is_author(p)]
    names = [i for i in ours if i not in beats and _bare(parts[i])]
    alone = [i for i in names if not re.search(r"(?i),| x ", parts[i])]  # not a list of artists
    # After "|" or "(" there are often tags: "| Sad Rap Beat", "(Trap Vibes)"
    after = [i for i in alone if i > first >= 0 and (i in dashed or not _GENRE.search(parts[i]))]

    if first in dashed and alone and alone[0] < first and _describe(parts[first]) and not dashed.intersection(after):
        return _strip(parts[alone[0]])  # "My Hood - 2Pac Type Beat | Inspiring"
    if after:
        return _strip(parts[after[0]])
    if quoted:
        return _tidy(quoted[0][1])
    for i in ours:  # "Type Beat - DARK" or "- 667", but not "- Boom Bap" or "- 140"
        if i - 1 in beats and i in dashed and i not in beats and not _GENRE.search(parts[i]) and not re.fullmatch(r"\W*(?:[5-9]\d|1\d\d|2[01]\d)\W*", parts[i]):
            return _strip(parts[i])
    for i in beats:  # "Griselda Type Beat Relic"
        rest = _TYPE.split(parts[i])[-1]
        if _TYPE.search(parts[i]) and _bare(rest) and not re.match(r"(?i)\s*(?:[x×&+,/]|ft|feat)(?!\w)", rest):
            return _strip(rest)
    if not _TYPE.search(text) and len(alone) > 1 and alone[1] in dashed:  # "Maes - MAUVE | Instru Rap"
        return _strip(parts[alone[1]])
    if names and (alone or names)[0] < max(first, 1):
        return _strip(parts[(alone or names)[0]])
    return next((_describe(parts[i]) for i in ours if _bare(parts[i])), "") or next(filter(None, (_describe(parts[i]) for i in ours)), "")


def guess(title, author=""):
    """The beat's name, or a short description when the title has none. Never empty."""
    return (_find(title, author) or _strip(title) or _tidy(title) or "Beat")[:80].strip()
