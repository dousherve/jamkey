"""Puts one of jamkey's templates in the user's Templates folder, for the installer.

newtemplate.py found                      the AutoTune versions on this Mac, one a line, the best first
newtemplate.py make <id> [name [name]]    a new template, with a voice for each name. Prints its path.
"""
import gzip
import plistlib
import re
import sys
import unicodedata
from pathlib import Path
from xml.parsers.expat import ExpatError
from xml.sax.saxutils import escape

import settings

HERE = Path(__file__).resolve().parent.parent / "templates"
COMPONENTS = ("/Library/Audio/Plug-Ins/Components", "~/Library/Audio/Plug-Ins/Components")
VERSIONS = {  # the newest first: the name, and what its Audio Unit is called for macOS
    "advanced": ("AutoTune Advanced", ("Advn", "Antr")),
    "autotune": ("AutoTune", ("Core", "Antr")),
    "artist": ("Auto-Tune Artist", ("ATxL", "VST ")),
}


def found():
    units = set()
    for folder in COMPONENTS:
        for info in Path(folder).expanduser().glob("*.component/Contents/Info.plist"):
            try:
                units |= {(u["subtype"], u["manufacturer"]) for u in plistlib.loads(info.read_bytes())["AudioComponents"]}
            except (OSError, ValueError, KeyError, TypeError, AttributeError, ExpatError):
                pass  # another plug-in's problem
    return [version for version, (_, unit) in VERSIONS.items() if unit in units]


def clean(name):
    """A name that's safe in a set. Live replaces # with the track's number."""
    name = "".join(c if c.isprintable() else " " for c in unicodedata.normalize("NFC", name) if c != "#")
    return " ".join(name.split())[:40].strip()


def fill(live_set, names):
    """Names the voices' tracks. One name: the second voice goes."""
    if len(names) == 1:
        live_set = re.sub(r"\s*<AudioTrack (?:(?!<AudioTrack ).)*</AudioTrack>(?=\s*<ReturnTrack )", "", live_set, flags=re.S)
    for n, name in enumerate(names, 1):
        live_set = re.sub(rf'(?<=Name Value="[#{n + 1}] )Voice {n}(?=")', lambda _: escape(name, {'"': "&quot;"}), live_set)
    return live_set


def make(version, names):
    live_set = gzip.decompress((HERE / f"{version}.als").read_bytes()).decode()
    data = gzip.compress(fill(live_set, names).encode())
    folder = Path(settings.TEMPLATES).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    name = first = f"jamkey ({VERSIONS[version][0]})"
    n = 1
    while True:
        path = folder / f"{name}.als"
        try:
            file = path.open("xb")  # never over another one
            break
        except FileExistsError:
            n += 1
            name = f"{first} {n}"
    try:
        with file:
            file.write(data)
    except OSError:
        path.unlink()
        raise
    if settings.template() is None:
        try:
            settings.save(template=name)
        except OSError as e:
            print(f"The template is there, but it couldn't be chosen in jamkey's settings: {e}", file=sys.stderr)
    return path


def main(args):
    if args == ["found"]:
        for version in found():
            print(version)
        return 0
    names = [name for name in map(clean, args[2:]) if name]
    if args[:1] != ["make"] or len(args) < 2 or args[1] not in VERSIONS or len(names) > 2:
        print(f"{__doc__}\nid: {', '.join(VERSIONS)}", file=sys.stderr)
        return 2
    try:
        print(make(args[1], names))
    except OSError as e:
        print(f"The template couldn't be made: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
