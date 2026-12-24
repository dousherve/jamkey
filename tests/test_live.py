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
    def show_message(self, words): self.live.shown.append(words)
    def disconnect(self): pass


Thing = types.SimpleNamespace
sys.modules["Live"] = Thing(Application=Thing(get_application=lambda: Thing(view=Thing(show_view=lambda _: None, focus_view=lambda _: None))))
sys.modules["_Framework"] = types.ModuleType("_Framework")
sys.modules["_Framework.ControlSurface"] = types.SimpleNamespace(ControlSurface=ControlSurface)
import jamkey as script

script.PORT = 49011
script.subprocess = types.SimpleNamespace(Popen=lambda *a, **k: types.SimpleNamespace(pid=0, terminate=lambda: None), DEVNULL=None)
script.HOME = tempfile.mkdtemp()


class Menu:
    min, max = 0, 11
    refuses, loading = False, 0  # as when a macro controls it; the times it's looked at before it has loaded
    def __init__(self, name, labels, value): self.name, self.labels, self._value, self.sets = name, labels, float(value), 0; self.max = len(labels) - 1
    def str_for_value(self, v): self.loading -= v == 0 and self.loading > 0; return "" if self.loading else self.labels[int(v)]
    @property
    def value(self): return self._value
    @value.setter
    def value(self, v):
        if self.refuses: raise RuntimeError("Can't set the value of a disabled parameter")
        self._value = v; self.sets += 1


# What Live really shows for each version (its Audio Unit, its VST3), seen in Live 12.4.17. Only the start of the Scale menus matters.
CHROMATIC_FIRST = ["Chromatic", "Major", "Minor", "Harmonic Minor"]
VERSIONS = {"AutoTune": CHROMATIC_FIRST + ["Dorian"] * 11, "AutoTune Advanced": CHROMATIC_FIRST + ["Dorian"] * 36, "Auto-Tune Artist": ["Major", "Minor", "Chromatic", "Ling Ln", "Just Major", "Just Minor"] + ["Pelog"] * 23}


class Squeezed(Menu):
    """The whole menu in 0..1, as in every VST3. numbers: how Live shows it before the window has been opened. An Audio Unit isn't always squeezed."""
    def __init__(self, name, labels, value, numbers=False): super().__init__(name, labels, value / (len(labels) - 1)); self.max, self.numbers = 1, numbers
    def str_for_value(self, v): return "%.2f" % v if self.numbers else self.labels[int(v * (len(self.labels) - 1) + .5)]


class Numbered(Menu):
    def str_for_value(self, v): return str(int(v))


class Spelled(Squeezed):
    """Antares writes the black notes in another way when the scale changes."""
    def str_for_value(self, v): return {"D#": "Eb", "A#": "Bb"}.get(n := super().str_for_value(v), n)


class Track:
    can_be_armed = has_audio_input = True; is_foldable = False
    def __init__(self, name, armed=False, tuned=True):
        self.name, self.arm, self.arrangement_clips, self.take_lanes, self.clip_slots = name, armed, [], [], [Thing(has_clip=False, clip=None)]
        self.devices = [tuner("AutoTune", Menu("Key", script.NAMES, 7), Menu("Scale", ["Chromatic", "Major", "Minor"], 1))] if tuned else []
    def create_audio_clip(self, path, at): self.arrangement_clips.append(c := Thing(path=path, at=at, is_audio_clip=True)); return c
    def duplicate_clip_to_arrangement(self, clip, at): self.create_audio_clip(clip.path, at)
    def delete_clip(self, clip): self.arrangement_clips.remove(clip)
    def create_take_lane(self): self.take_lanes.append(lane := Track("", tuned=False)); return lane


def tuner(version, *parameters): return Thing(class_name="AuPluginDevice", class_display_name=version, can_have_chains=False, parameters=list(parameters))
def voice(name, armed=False): return Track(name, armed)


def opened(path, ticks=10, tracks=None):
    song = Thing(file_path=path, tempo=110.0, root_note=7, scale_name="Major", tracks=tracks or [voice("Nova", True), voice("Juno")], return_tracks=[], log=[], shown=[])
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
    return [ask(live, root=9, mode="minor"), ask(live, tempo=130), ask(live, arm="Juno"), ask(live, root=None, mode="chromatic")]


def test_new_set():
    song, live = opened("")
    assert ask(live, root=9, mode="minor") == {"voices": 2} and ask(live, tempo=130) == {"tempo": 130.0} and ask(live, arm="Juno")["singers"][1]["armed"]
    assert state(song) == (130.0, 9, "Minor", [(False, [9.0, 2.0]), (True, [9.0, 2.0])]) and ask(live, ask="singers")["project"] is None
    song.file_path = "/Users/me/Music/My song Project/My song.als"  # saved meanwhile: it's a project now
    before = state(song); everything(live); assert state(song) == before
    live.disconnect()


def test_saved_set():
    song, live = opened("/Users/me/Music/My song Project/My song.als"); before = state(song)
    assert all(a["voices"] == a["tempo"] == 0 and a["project"] == "My song" for a in everything(live))
    assert state(song) == before and ask(live, ask="singers") == {"singers": [{"name": "Nova", "armed": True}, {"name": "Juno", "armed": False}], "project": "My song", "open": None}
    live.disconnect()


def test_nothing_before_the_set_is_open():
    song, live = opened("", ticks=3); before = state(song)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(b'{"tempo": 130}', ("127.0.0.1", script.PORT)); time.sleep(.05); live.update_display(); assert state(song) == before
    live.disconnect()


SOUND, NOTES = Thing(is_audio_clip=True), Thing(is_audio_clip=False)


def test_recovered_set():
    """After a crash, Live may open a project without its file. It isn't a new set: there's sound in it."""
    places = {"arrangement": lambda t, c: t.arrangement_clips.append(c), "session": lambda t, c: t.clip_slots.append(Thing(has_clip=True, clip=c)), "takes": lambda t, c: t.take_lanes.append(Thing(arrangement_clips=[c]))}
    for path in ("", None):
        for name, put in places.items():
            tracks = [voice("Nova", True), voice("Juno")]; put(tracks[1], NOTES); put(tracks[1], SOUND); song, live = opened(path, tracks=tracks); before = state(song)
            assert all(a["voices"] == a["tempo"] == 0 and a["project"] for a in everything(live)) and ask(live, ask="singers")["project"] and state(song) == before, name
            tracks[1].arrangement_clips = tracks[1].take_lanes = tracks[1].clip_slots = []; assert ask(live, tempo=130)["project"]  # decided once
            song.file_path = "/Users/me/My song.als"; assert ask(live, ask="singers")["project"] == "My song"; live.disconnect()
    class Odd(Track):
        arrangement_clips = property(lambda self: 1 / 0, lambda self, clips: None)
    song, live = opened("", tracks=[voice("Nova"), Odd("?")]); assert ask(live, tempo=130)["project"] and song.tempo == 110; live.disconnect()  # in doubt
    # A template may have notes, and groups, which have no clips to look at. What's recorded later doesn't make it a project.
    group, tracks = Odd("Group", tuned=False), [voice("Nova", True), voice("Juno")]; group.is_foldable, group.can_be_armed = True, False; [put(tracks[0], NOTES) for put in places.values()]
    song, live = opened("", tracks=[group, *tracks]); [put(tracks[0], SOUND) for put in places.values()]
    assert ask(live, ask="singers")["project"] is None and ask(live, root=9, mode="minor") == {"voices": 2} and ask(live, tempo=130) == {"tempo": 130.0}; song.file_path = "/x/Mine.als"; assert ask(live, tempo=140)["project"] == "Mine" and song.tempo == 130; live.disconnect()


def test_versions():
    """Every version gets the right entry of its own menu, whether Live shows labels, numbers or 0..1. One we don't know is left alone rather than set wrong."""
    shown = lambda p: p.labels[round(p.value * (len(p.labels) - 1) / p.max)]; at = lambda p: round(p.value * (len(p.labels) - 1), 2)
    def tuned(root, mode, *devices):
        nova = voice("Nova"); nova.devices = list(devices); song, live = opened("", tracks=[nova]); n = ask(live, root=root, mode=mode)["voices"]; live.disconnect(); return n, [tuple(shown(p) for p in d.parameters) for d in devices]
    for root, mode in [(None, "chromatic"), *((r, m) for r in range(12) for m in ("major", "minor"))]:
        all_ways = [tuner(v, *(kind(n, labels, 4) for n, labels in (("Key", script.NAMES), ("Scale", scales)))) for v, scales in VERSIONS.items() for kind in ((Menu, Numbered, Squeezed) if v != "Auto-Tune Artist" else (Squeezed, lambda *a: Squeezed(*a, True)))]  # all in one set
        all_ways += [tuner(v, Spelled("Key", script.NAMES, 4), Squeezed("Scale", scales, 4)) for v, scales in VERSIONS.items()]
        n, got = tuned(root, mode, *all_ways); assert n == len(all_ways) == 11 and set(got) == {("E" if root is None else script.NAMES[root], mode.capitalize())}, (root, mode, got)
        assert root is None or all(abs(at(p) - round(at(p))) < .3 for d in all_ways for p in d.parameters if p.max == 1)  # not on the edge between two entries
    # Without labels, a name or a menu we don't know: nothing changes, not even the key alone.
    artist, other = VERSIONS["Auto-Tune Artist"], VERSIONS["AutoTune"]; key = lambda kind=Numbered: kind("Key", script.NAMES, 4)
    unknown = [tuner("Auto-Tune Pro", key(), Numbered("Scale", artist, 5)), tuner("AutoTune", key(), Numbered("Scale", artist, 5)), tuner("Auto-Tune Pro", key(lambda *a: Squeezed(*a, True)), Squeezed("Scale", artist, 5, True)), tuner("AutoTune Advanced", key(), Menu("Scale", ["Dur", "Moll"], 1))]
    before = [tuple(shown(p) for p in d.parameters) for d in unknown]; assert tuned(9, "minor", *unknown) == (0, before) and all(p.sets == 0 for d in unknown for p in d.parameters)
    assert tuned(9, "minor", tuner("Auto-Tune Pro", key(Squeezed), Squeezed("Scale", artist, 5))) == (1, [("A", "Minor")])  # with labels, any version


def test_one_that_refuses():
    for n in (0, 1):
        song, live = opened(""); song.tracks[0].devices[0].parameters[n].refuses = True
        assert ask(live, root=9, mode="minor") == {"voices": 1} and state(song)[3][1][1] == [9.0, 2.0] and (song.root_note, song.scale_name) == (9, "Minor"); live.disconnect()


def test_without_autotune():
    """The key is sent again every few seconds, but a scale chosen by hand stays until it really changes."""
    song, live = opened("", tracks=[Track("Guitar", tuned=False)]); send = lambda root: ask(live, root=root, mode="minor") == {"voices": 0} and (song.root_note, song.scale_name)
    assert send(5) == (5, "Minor"); song.root_note, song.scale_name = 2, "Dorian"; n = len(song.shown); assert send(5) == send(5) == (2, "Dorian") and len(song.shown) == n
    assert send(6) == (6, "Minor") and send(5) == (5, "Minor"); song.tracks.append(voice("Nova")); assert ask(live, root=5, mode="minor") == {"voices": 1} and "1 voice" in song.shown[-1]; live.disconnect()


def project(tracks=None, plan={}, name="Dark.als", ticks=150):
    """Open a set that jamkey made. plan: what's different in jamkey.json."""
    folder = Path(tempfile.mkdtemp()); (folder / name).write_bytes(b"live set"); clips = [{"file": f"{n}.wav", "singer": "Juno", "take": n, "at": 4 * n} for n in (1, 2)]
    (folder / "jamkey.json").write_text(json.dumps({"set": "Dark.als", "size": 8, "title": "Dark", "key": {"root": 5, "mode": "minor"}, "bpm": 120, "beat": "Beat.wav", "beatSeconds": 60, "clips": clips, "lang": "en", **plan}))
    return opened(str(folder / name), ticks, tracks or [Track("Beat", tuned=False), voice("Nova"), voice("Juno")])


def test_accents():
    """Live spells "À" in two characters, and jamkey wrote it in one: it's the same set."""
    for ours, lives in (("PARLE \u00c0 LOLA.als", "PARLE A\u0300 LOLA.als"), ("PARLE A\u0300 LOLA.als", "PARLE \u00c0 LOLA.als")):
        song, live = project(plan={"set": ours}, name=lives); assert len(song.tracks[0].arrangement_clips) == 1 and song.tempo == 120 and song.root_note == 5; live.disconnect()


def test_filled():
    song, live = project(); beat, nova, juno = song.tracks
    assert [Path(c.path).name for c in beat.arrangement_clips] == ["Beat.wav"] and not nova.arrangement_clips and [(Path(c.path).name, c.at) for c in juno.arrangement_clips] == [("1.wav", 8), ("2.wav", 16)] and len(juno.take_lanes) == 2
    assert (song.tempo, song.root_note, song.scale_name) == (120, 5, "Minor") and all(t.devices[0].parameters[0].value == 5 for t in (nova, juno)) and song.shown[-1].endswith("3 clips. Save the set to keep it."); live.disconnect()


def test_on_the_bars():
    """The beat starts a little later so that its bars are the project's: the voices and their takes follow, to the sample."""
    clips = [{"file": f"{n}.wav", "singer": "Juno", "take": n, "at": at} for n, at in ((1, 0), (2, 3.21457), (3, 91.00003))]
    def places(**plan):
        song, live = project(plan={"clips": clips, "beatSeconds": 200, **plan}); beat, nova, juno = song.tracks; assert not nova.arrangement_clips and len(juno.take_lanes) == 3; live.disconnect()
        assert song.current_song_time == beat.arrangement_clips[0].at; return [c.at * 60 / song.tempo for c in (*beat.arrangement_clips, *juno.arrangement_clips, *(x for lane in juno.take_lanes for x in lane.arrangement_clips))]
    for bpm in (86, 120, 142.5, 166):
        before = places(bpm=bpm); assert before == places(bpm=bpm, start=0) and before[0] == 0 and all(abs(p - c["at"]) < 1e-9 for p, c in zip(before[1:], clips * 2)), before
        for samples in (480, 33601, 100003): start = samples / 48000; after = places(bpm=bpm, start=start); assert abs(after[0] - start) < 1e-9 and len(after) == 7 and all(abs(b - a - start) < 1e-9 for a, b in zip(before, after)), (bpm, start, after)


def test_not_filled():
    """Saved since, under another name, or with clips already: it's somebody's work."""
    def left(why, tracks=None, **how):
        song, live = project(tracks, **how); assert state_of(song) == (110.0, 7, "Major", [7.0, 7.0]) and all(len(t.arrangement_clips) == (t.name == "Mine") and not t.take_lanes for t in song.tracks), why; live.disconnect(); return song.shown
    state_of = lambda song: (song.tempo, song.root_note, song.scale_name, [t.devices[0].parameters[0].value for t in song.tracks if t.devices])
    assert left("another size", plan={"size": 9}) == left("another name", name="Dark 2.als") == left("no title", plan={"title": ""}) == []
    mine = Track("Mine", tuned=False); mine.arrangement_clips.append(SOUND); words, = left("clips", [mine, voice("Nova"), voice("Juno")]); assert "already has clips" in words  # it says so


def test_slow_plug_ins():
    """The key is set once they've loaded, and only once, even if one takes longer than the others."""
    def tracks(*ticks):
        some = [Track("Beat", tuned=False), *(voice(n) for n in ("Nova", "Juno")[:len(ticks)])]
        for t, n in zip(some[1:], ticks): t.devices[0].parameters[1].loading = n
        return some
    def loading(*ticks):
        song, live = project(tracks(*ticks), {"clips": []}); live.disconnect(); return [(p.value, p.sets) for t in song.tracks[1:] for p in t.devices[0].parameters], [w for w in song.shown if "voice" in w and "adding" not in w], song
    done = [(5, 1), (2, 1)]
    for ticks in ((0, 0), (3, 3), (2, 9)): a, b, _ = loading(*ticks); assert a == 2 * done and b == ["jamkey: F Minor on 2 voices"], (ticks, a, b)
    a, b, _ = loading(0, 30); assert a[:2] == done and [v for v, _ in a[2:]] == [5, 2] and b == ["jamkey: F Minor on 1 voice"], (a, b)  # after the beat is there
    a, b, song = loading(); assert a == [] and len(b) == 1 and len(song.tracks[0].arrangement_clips) == 1 and (song.root_note, song.scale_name) == (5, "Minor"), b
    song, live = project(tracks(0, 200), {"clips": []}, ticks=300); assert [p.value for p in song.tracks[2].devices[0].parameters] == [5, 2]; live.disconnect()  # an old Mac
    song, live = project(tracks(0, 40), {"clips": []}, ticks=30); late = song.tracks[2].devices[0].parameters; assert "Save the set" in song.shown[-1]
    Path(song.file_path).write_bytes(b"saved by hand")
    for _ in range(80): live.update_display()
    assert late[1].sets == 0 and song.tracks[1].devices[0].parameters[0].value == 5; live.disconnect()  # saved meanwhile: it's theirs
    song, live = project(plan={"clips": []}, ticks=12); Path(song.file_path).write_bytes(b"saved by hand"); [live.update_display() for _ in range(100)]; assert not song.tracks[0].arrangement_clips and song.root_note == 7; live.disconnect()  # or even before the beat was there


def test_ready():
    """Which beat's project is open, once there's nothing left to add. YouTube pauses then, not before."""
    beat = lambda live: ask(live, ask="singers")["open"]
    song, live = project(plan={"id": "a" * 11}, ticks=12); assert beat(live) is None and not song.tracks[0].arrangement_clips
    while not any("filled" in w for w in song.log): assert beat(live) is None or "filled" in song.log[-1]
    assert beat(live) == "a" * 11 and song.tracks[0].arrangement_clips; live.disconnect()
    song, live = project(plan={"id": "a" * 11, "size": 9}); assert beat(live) == "a" * 11 and not song.tracks[0].arrangement_clips; live.disconnect()  # yours by now, and open again
    for path in ("", "/Users/me/My song.als"): song, live = opened(path); assert beat(live) is None; live.disconnect()
    broken = Track("Beat", tuned=False); broken.create_audio_clip = lambda *a: 1 / 0; song, live = project([broken, voice("Nova")], {"id": "a" * 11}); assert beat(live) is None and "couldn't finish" in song.shown[-1]; live.disconnect()


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
