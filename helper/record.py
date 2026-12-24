"""Record the sound card until told to stop. Run as: record.py FOLDER HEARTBEAT

Writes voice.wav (the mic, dry) and heard.wav (what the headphones play, through the Scarlett's loopback),
and adds to log.jsonl. Runs on its own, so opening another set in Live doesn't interrupt the jam; it stops by
itself when nobody has touched the HEARTBEAT file for a minute (Live was closed), not counting the time the Mac sleeps.
"""
import os
import queue
import shutil
import signal
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

import jamlog
from lang import say

DEVICE = os.environ.get("JAMKEY_DEVICE", "Scarlett")
VOICE, HEARD = [0], [2, 3]  # Scarlett 4th Gen: 1-2 are the inputs, 3-4 the loopback
STALE = float(os.environ.get("JAMKEY_STALE", 60))
MAX_BYTES = int(os.environ.get("JAMKEY_MAX_BYTES", 3_500_000_000))  # a WAV file can't pass 4 GB
MIN_FREE = 2_000_000_000


class Wav:
    """A 24-bit WAV file that stays readable if we're killed: its header is kept up to date."""

    def __init__(self, path, channels, rate):
        self.file, self.channels, self.rate, self.bytes = open(path, "wb"), channels, rate, 0
        self.save()

    def write(self, data):
        self.file.write(data)
        self.bytes += len(data)

    def save(self):
        align = self.channels * 3
        self.file.seek(0)
        self.file.write(b"RIFF" + struct.pack("<I", 36 + self.bytes + self.bytes % 2) + b"WAVEfmt " + struct.pack(
            "<IHHIIHH", 16, 1, self.channels, self.rate, self.rate * align, align, 24) + b"data" + struct.pack("<I", self.bytes))
        self.file.seek(0, 2)
        self.file.flush()

    def close(self):
        self.file.write(b"\0" * (self.bytes % 2))
        self.save()
        self.file.close()


def sound_card(put):
    """Start listening to the Scarlett. put(bytes, wall time of the first sample, samples were lost)"""
    import sounddevice as sd
    found = [d for d in sd.query_devices() if DEVICE.lower() in d["name"].lower() and d["max_input_channels"]]
    if not found:
        raise LookupError(say("Plug in the {device} to record", device=DEVICE))
    device, channels = found[0], min(found[0]["max_input_channels"], 4)

    def callback(data, _frames, at, status):
        put(bytes(data), time.time() - (at.currentTime - at.inputBufferAdcTime), bool(status.input_overflow))

    # The card's own rate: asking for another one would change it for Live too.
    stream = sd.RawInputStream(device=device["index"], channels=channels, dtype="int24", latency="high",
                               samplerate=device["default_samplerate"], callback=callback)
    stream.start()
    return stream, device["name"], channels, int(device["default_samplerate"])


def main(folder, heartbeat):
    folder, heartbeat = Path(folder), Path(heartbeat)
    blocks, stop = queue.Queue(), []
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: stop.append("stopped"))
    try:
        if fake := os.environ.get("JAMKEY_FAKE_CARD"):  # tests
            sys.path.insert(0, os.path.dirname(fake))
            from fake_card import sound_card as open_card
        else:
            open_card = sound_card
        stream, name, channels, rate = open_card(lambda *block: blocks.put(block))
    except LookupError as e:
        return jamlog.add(folder, "error", message=str(e))
    except Exception as e:
        print("recorder:", repr(e), file=sys.stderr, flush=True)
        return jamlog.add(folder, "error", message=say("The sound card couldn't be opened"))

    wanted = {"voice": VOICE, "heard": HEARD} if channels >= 4 else {"voice": VOICE}
    files, part, frame, saved, heard_mic = {}, 0, 0, 0.0, False
    touched, alive = None, 0.0  # the heartbeat's time, and when it last changed: monotonic() stops while the Mac sleeps
    while not stop:
        try:
            data, wall, lost = blocks.get(timeout=3)
        except queue.Empty:
            stop.append("unplugged")
            break
        if not files or any(f.bytes > MAX_BYTES for f in files.values()):
            for f in files.values():
                f.close()
            part += 1
            names = {k: f"{k}.wav" if part == 1 else f"{k} {part}.wav" for k in wanted}
            files = {k: Wav(folder / n, len(wanted[k]), rate) for k, n in names.items()}
            if part == 1:
                jamlog.add(folder, "start", wall=wall, device=name, rate=rate)
            jamlog.add(folder, "files", frame=frame, **names)
        samples = np.frombuffer(data, np.uint8).reshape(-1, channels, 3)
        for k, f in files.items():
            f.write(samples[:, wanted[k]].tobytes())
        heard_mic = heard_mic or bool(samples[:, VOICE].any())
        now = time.monotonic()
        if lost or now - saved > 5:
            # Ties samples to clock time, which is how the beat's position is known.
            jamlog.add(folder, "clock", wall=wall, frame=frame, **({"lost": True} if lost else {}))
            for f in files.values():
                f.save()
            if saved and not heard_mic:
                jamlog.add(folder, "silent")  # a real mic is never perfectly silent: macOS is blocking it
                heard_mic = True
            saved = now
            try:
                if (last := heartbeat.stat().st_mtime_ns) != touched:
                    touched, alive = last, now
                elif now - alive > STALE:
                    stop.append("closed")
            except OSError:
                stop.append("closed")
            if shutil.disk_usage(folder).free < MIN_FREE:
                stop.append("full")
        frame += len(samples)
    for f in files.values():
        f.close()
    jamlog.add(folder, "stop", frame=frame, reason=stop[0])
    jamlog.write_summary(folder)
    subprocess.Popen([sys.executable, str(Path(__file__).with_name("sound.py")), str(folder)], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    signal.alarm(5)  # everything is saved: if the card is stuck, macOS ends us
    try:
        stream.stop()
        stream.close()
    except Exception as e:  # the card is gone
        print("recorder:", repr(e), file=sys.stderr, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
