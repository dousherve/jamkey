"""Which sound card or microphone records a jam, and what's on its inputs. Run alone, it lists what's connected.

A process keeps seeing the cards that were there when it started. So the helper never lists them itself: it runs this.
Listing them doesn't ask for the microphone's permission.
"""
import ctypes
import json
import os
import struct
import subprocess
import sys

import settings
from lang import say

# From Focusrite's user guides: a name, the inputs it has at least, the mic's, and the first of the loopback's two.
# The older 18i8 and 18i20 have the same names but no loopback, and fewer inputs.
KNOWN = (("Scarlett Solo", 4, 2, 3), ("Scarlett 2i2", 4, 1, 3), ("Scarlett 4i4", 6, 1, 5), ("Scarlett 8i6", 10, 1, 9), ("Scarlett 16i16", 8, 1, 7), ("Scarlett 18i16", 10, 1, 9),
         ("Scarlett 18i8", 20, 1, 11), ("Scarlett 18i20 4th Gen", 10, 1, 9), ("Scarlett 18i20", 20, 1, 9), ("Vocaster One", 10, 5, 7), ("Vocaster Two", 14, 5, 11))
CABLES = ("usb ", "thun", "1394", "pci ", "eavb")  # how an external card is connected, for Core Audio


def connected():
    """What can record: [{"name", "inputs", "card": whether it's a sound card, and not a headset, a webcam or the Mac's own mic}]"""
    if fake := os.environ.get("JAMKEY_FAKE_CARD"):  # tests
        sys.path.insert(0, os.path.dirname(fake))
        from fake_card import connected
        return connected()
    audio = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
    text = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    text.CFStringGetCString.argtypes = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32
    text.CFRelease.argtypes = [ctypes.c_void_p]

    def get(thing, what, scope="glob"):
        """A property of Core Audio's, as bytes. Empty if it can't be told."""
        address = struct.pack("=3I", *(int.from_bytes(x.encode()) for x in (what, scope)), 0)
        size = ctypes.c_uint32()
        if audio.AudioObjectGetPropertyDataSize(thing, address, 0, None, ctypes.byref(size)):
            return b""
        data = ctypes.create_string_buffer(size.value)
        return b"" if audio.AudioObjectGetPropertyData(thing, address, 0, None, ctypes.byref(size), data) else data.raw[:size.value]

    def name(device):
        string, out = int.from_bytes(get(device, "lnam"), "little"), ctypes.create_string_buffer(1000)
        if string:
            text.CFStringGetCString(string, out, len(out), 0x08000100)  # UTF-8
            text.CFRelease(string)
        return out.value.decode()

    def channels(device, scope):
        buffers = get(device, "slay", scope)  # an AudioBufferList
        return sum(struct.unpack_from("<I", buffers, 8 + 16 * i)[0] for i in range(int.from_bytes(buffers[:4], "little")))

    devices = [(name(d), channels(d, "inpt"), channels(d, "outp"), get(d, "tran")[::-1].decode()) for d in struct.iter_unpack("<I", get(1, "dev#")) for d in d]
    heard = {name for name, _, outputs, _ in devices if outputs}  # some cards are two devices with the same name: one records, one plays
    return [{"name": name, "inputs": inputs, "card": cable in CABLES and inputs > 1 and name in heard} for name, inputs, _, cable in devices if inputs]


def listed():
    """The same, from a process that has just started."""
    done = subprocess.run([sys.executable, __file__], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)
    if done.returncode:
        raise OSError(f"cards: {done.stderr.strip()[-300:]}")
    return json.loads(done.stdout)


def chosen():
    """The name of the one chosen in the settings. None: jamkey picks."""
    name = settings.load().get("card")
    return name if isinstance(name, str) else None


def pick(found):
    """The one that records: the one chosen, or by itself a Scarlett, then the sound card with the most inputs. None: it isn't there."""
    if name := chosen():
        return next((c for c in found if c["name"] == name), None)
    return max((c for c in found if c["card"] or "Scarlett" in c["name"]), key=lambda c: ("Scarlett" in c["name"], c["inputs"]), default=None)


def missing():
    if name := chosen():
        return say("Connect {card} to record, or choose another mic in jamkey's settings on the Mac", card=name)
    return say("Plug in a sound card to record, or choose a mic in jamkey's settings on the Mac")


def known(card):
    """The mic's input and the loopback's first one, for the cards that need no setup. Else None."""
    return next(((mic, loopback) for name, inputs, mic, loopback in KNOWN if name in card["name"] and card["inputs"] >= inputs), None)


def said(card=None):
    """What the user said about the inputs: of every card, by name, or of this one."""
    saved = settings.load().get("inputs")
    saved = {k: v for k, v in saved.items() if isinstance(v, dict)} if isinstance(saved, dict) else {}
    return saved.get(card["name"], {}) if card else saved


def pairs(card, mic):
    """The first of any two inputs where a loopback can be. When their number is odd (a mic and a card, put together in Audio MIDI Setup), that's anywhere."""
    return [n for n in range(1, card["inputs"], 1 if card["inputs"] % 2 else 2) if mic not in (n, n + 1)]


def layout(card):
    """The mic's input, and the first of the two that carry what the headphones play, if any. Counted from 1."""
    mic, loopback = known(card) or (1, said(card).get("loopback"))
    if type(n := said(card).get("mic")) is int and n > 0:
        mic = n
    return mic, loopback if loopback in pairs(card, mic) else None


def settle(changes):
    """What the settings sheet shows, after changing what it asks for: "card", or the "mic" or the "loopback" of the card called "of"."""
    found = listed()
    names = list(dict.fromkeys(c["name"] for c in found))
    if "card" in changes:
        if changes["card"] not in (None, chosen(), *names):
            raise ValueError("no such card")
        settings.save(card=changes["card"])
    card = pick(found)
    if card and changes.get("of") == card["name"]:
        about = {k: changes[k] for k in ("mic", "loopback") if k in changes}
        if any(v is not None and type(v) is not int for v in about.values()):
            raise ValueError("bad input")
        settings.save(inputs={**said(), card["name"]: {**said(card), **about}})
    mic, loopback = layout(card) if card else (None, None)
    return {"card": chosen(), "cards": names, "using": card and card["name"], "mic": mic, "loopback": loopback,
            "mics": [n for n in range(1, max(card["inputs"], mic) + 1) if loopback is None or n not in (loopback, loopback + 1)] if card else [],
            "loopbacks": pairs(card, mic) if card and not known(card) else []}  # to choose from


if __name__ == "__main__":
    print(json.dumps(connected()))
