"""Stands in for the Scarlett: four channels in real time. The sound at any moment is known, so tests can check timing.

Input 1 is a quiet noise. The loopback plays NOISE from the start of every ten-second period of the clock.
JAMKEY_FAKE_UNPLUG=seconds makes it stop, JAMKEY_FAKE_MISSING=1 makes it absent.
JAMKEY_FAKE_STUCK is a file that says where it hangs: "open", "close", or "deaf" for a recorder that won't stop.
"""
import os
import signal
import threading
import time

import numpy as np

RATE, BLOCK = 48000, 1024
PERIOD = 10 * RATE
NOISE = (np.random.default_rng(1).uniform(-0.4, 0.4, PERIOD) * 2**23).astype("<i4")


def pack(channels):
    """int32 columns -> packed 24-bit"""
    return np.stack(channels, 1).astype("<i4").view(np.uint8).reshape(len(channels[0]), -1, 4)[:, :, :3].tobytes()


def sound_card(put):
    if os.environ.get("JAMKEY_FAKE_MISSING"):
        raise LookupError("Plug in the Scarlett to record")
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

    def play():
        n = 0
        while running[0] and n / RATE < unplug:
            wall = began + n / RATE
            time.sleep(max(0, wall + BLOCK / RATE - time.time()))
            beat = NOISE[(round(wall * RATE) + np.arange(BLOCK)) % PERIOD]
            put(pack([beat // 100, beat * 0, beat, beat]), wall, False)
            n += BLOCK

    threading.Thread(target=play, daemon=True).start()

    class Stream:
        def stop(self):
            running[0] = False
            if stuck == "close":
                time.sleep(1000)

        def close(self):
            pass
    return Stream(), "Fake 2i2", 4, RATE
