"""Stands in for the sound cards, in real time. The sound at any moment is known, so tests can check timing.

A loopback plays NOISE from the start of every ten-second period of the clock. Any other input is a quieter one: NOISE // (100 x its number).
JAMKEY_FAKE_CARDS is a file with the ones connected, like SCARLETT below. Without it, that's the only one.
JAMKEY_FAKE_UNPLUG=seconds makes it stop, JAMKEY_FAKE_MISSING=1 makes it absent.
JAMKEY_FAKE_STUCK is a file that says where it hangs: "open", "close", or "deaf" for a recorder that won't stop.
"""
import json
import os
import signal
import threading
import time

import numpy as np

RATE, BLOCK = 48000, 1024
PERIOD = 10 * RATE
NOISE = (np.random.default_rng(1).uniform(-0.4, 0.4, PERIOD) * 2**23).astype("<i4")
SCARLETT = {"name": "Scarlett 2i2 4th Gen", "inputs": 4, "card": True, "rate": RATE, "loopback": 3}


def connected():
    if os.environ.get("JAMKEY_FAKE_MISSING"):
        return []
    try:
        return json.load(open(os.environ["JAMKEY_FAKE_CARDS"]))
    except (KeyError, OSError):
        return [SCARLETT]


def pack(channels):
    """int32 columns -> packed 24-bit"""
    return np.stack(channels, 1).astype("<i4").view(np.uint8).reshape(len(channels[0]), -1, 4)[:, :, :3].tobytes()


def sound_card(name, channels, put):
    card = next(c for c in connected() if c["name"] == name)
    if channels > card["inputs"]:
        raise ValueError("Invalid number of channels")
    rate, loopback = card.get("rate", RATE), card.get("loopback", -1)
    try:
        stuck = open(os.environ["JAMKEY_FAKE_STUCK"]).read()
    except (KeyError, OSError):
        stuck = ""
    if stuck in ("open", "deaf"):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)  # Python can't hear it while the card's own code hangs
    if stuck == "open":
        time.sleep(1000)
    unplug, running = float(os.environ.get("JAMKEY_FAKE_UNPLUG", "inf")), [True]
    began = time.time()
    first = round(began * rate)  # once: rounded for each block, two of them may not follow each other

    def play():
        n = 0
        while running[0] and n / rate < unplug:
            wall = began + n / rate
            time.sleep(max(0, wall + BLOCK / rate - time.time()))
            beat = NOISE[(first + n + np.arange(BLOCK)) % PERIOD]
            put(pack([beat if k in (loopback, loopback + 1) else beat // (100 * k) for k in range(1, channels + 1)]), wall, False)
            n += BLOCK

    threading.Thread(target=play, daemon=True).start()

    class Stream:
        def stop(self):
            running[0] = False
            if stuck == "close":
                time.sleep(1000)

        def close(self):
            pass
    return Stream(), rate
