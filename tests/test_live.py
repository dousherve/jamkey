"""The control script, with a stand-in for Live: what it may change, and where."""
import json
import socket
import sys
import tempfile
import time
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "live"))


class ControlSurface:
    def __init__(self, c): self.live = c
    def song(self): return self.live
    def update_display(self): pass
    def log_message(self, words): self.live.log.append(words)
    def show_message(self, words): pass
    def disconnect(self): pass


sys.modules["Live"] = types.ModuleType("Live")
sys.modules["_Framework"] = types.ModuleType("_Framework")
sys.modules["_Framework.ControlSurface"] = types.SimpleNamespace(ControlSurface=ControlSurface)
import jamkey as script

script.PORT = 49011
script.subprocess = types.SimpleNamespace(Popen=lambda *a, **k: types.SimpleNamespace(pid=0, terminate=lambda: None), DEVNULL=None)
script.HOME = tempfile.mkdtemp()


class Menu:
    min, max = 0, 11
    def __init__(self, name, labels, value): self.name, self.labels, self.value = name, labels, float(value); self.max = len(labels) - 1
    def str_for_value(self, v): return self.labels[int(v)]


def voice(name, armed=False):
    tune = types.SimpleNamespace(class_name="AuPluginDevice", can_have_chains=False, parameters=[Menu("Key", script.NAMES, 7), Menu("Scale", ["Chromatic", "Major", "Minor"], 1)])
    return types.SimpleNamespace(name=name, can_be_armed=True, arm=armed, has_audio_input=True, arrangement_clips=[], devices=[tune])


def opened(path, ticks=10):
    song = types.SimpleNamespace(file_path=path, tempo=110.0, root_note=7, scale_name="Major", tracks=[voice("LH", True), voice("Napp")], return_tracks=[], log=[])
    live = script.create_instance(song)
    for _ in range(ticks): live.update_display()
    return song, live


def state(song):
    return song.tempo, song.root_note, song.scale_name, [(t.arm, [p.value for p in t.devices[0].parameters]) for t in song.tracks]


def ask(live, **request):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(1); s.sendto(json.dumps(request).encode(), ("127.0.0.1", script.PORT)); time.sleep(.05); live.update_display()
        return json.loads(s.recv(4096))


def everything(live):
    return [ask(live, root=9, mode="minor"), ask(live, tempo=130), ask(live, arm="Napp"), ask(live, root=None, mode="chromatic")]


def test_new_set():
    song, live = opened("")
    assert ask(live, root=9, mode="minor") == {"voices": 2} and ask(live, tempo=130) == {"tempo": 130.0} and ask(live, arm="Napp")["singers"][1]["armed"]
    assert state(song) == (130.0, 9, "Minor", [(False, [9.0, 2.0]), (True, [9.0, 2.0])]) and ask(live, ask="singers")["project"] is None
    song.file_path = "/Users/me/Music/My song Project/My song.als"  # saved meanwhile: it's a project now
    before = state(song); everything(live); assert state(song) == before
    live.disconnect()


def test_saved_set():
    song, live = opened("/Users/me/Music/My song Project/My song.als"); before = state(song)
    assert all(a["voices"] == a["tempo"] == 0 and a["project"] == "My song" for a in everything(live))
    assert state(song) == before and ask(live, ask="singers") == {"singers": [{"name": "LH", "armed": True}, {"name": "Napp", "armed": False}], "project": "My song"}
    live.disconnect()


def test_nothing_before_the_set_is_open():
    song, live = opened("", ticks=3); before = state(song)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(b'{"tempo": 130}', ("127.0.0.1", script.PORT)); time.sleep(.05); live.update_display(); assert state(song) == before
    live.disconnect()


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
