"""The templates we ship, and the ones made from them for the user. No Ableton, no AutoTune needed."""
import binascii, collections, gzip, json, os, pathlib, plistlib, re, subprocess, sys, tempfile, unicodedata
import xml.etree.ElementTree as xml
ROOT = pathlib.Path(__file__).parent.parent; sys.path.insert(0, str(ROOT / "helper"))
import newtemplate
from project import plain

class Mac:
    """A user's folders, and the script as the installer calls it."""
    def __init__(self, settings=None):
        self.tmp = pathlib.Path(tempfile.mkdtemp()); self.sets = self.tmp / "User Library/Templates"; self.settings = self.tmp / "settings.json"
        if settings is not None: self.settings.write_text(json.dumps(settings))
    def run(self, *args): return subprocess.run([sys.executable, str(ROOT / "helper/newtemplate.py"), *args], env={**os.environ, "JAMKEY_TEMPLATES": str(self.sets), "JAMKEY_SETTINGS": str(self.settings)}, capture_output=True, text=True)
    def make(self, *args): r = self.run("make", *args); assert r.returncode == 0 and not r.stderr and r.stdout.count("\n") == 1, r; return pathlib.Path(r.stdout[:-1])
    def saved(self): return json.loads(self.settings.read_text())

def read(path): return xml.fromstring(gzip.decompress(path.read_bytes()))
def value(e, path): return e.find(path).get("Value")
def names(live_set): return [value(t, "Name/EffectiveName") for t in live_set.iter("AudioTrack")]

def test_shipped():
    assert sorted(p.stem for p in (ROOT / "templates").iterdir()) == sorted(newtemplate.VERSIONS)
    for version, (name, unit) in newtemplate.VERSIONS.items():
        text = gzip.decompress((ROOT / f"templates/{version}.als").read_bytes()).decode(); s = xml.fromstring(text); song = s.find("LiveSet")
        assert s.get("Creator") == "Ableton Live 12.3" and names(s) == ["1 Beat", "2 Voice 1", "3 Voice 2"], (version, s.attrib, names(s))
        # Audio Units only, and in the voices only.
        assert not list(s.iter("PluginDevice")) and not list(s.iter("Vst3PluginInfo")) and not list(s.iter("VstPluginInfo")) and "MxDevice" not in text
        beat, *voices = s.iter("AudioTrack"); assert not list(beat.find("DeviceChain/DeviceChain/Devices"))
        states = []
        for v in voices:
            [device] = v.find("DeviceChain/DeviceChain/Devices"); info = device.find("PluginDesc/AuPluginInfo"); assert device.tag == "AuPluginDevice" and value(info, "Name") == name
            assert tuple(int(value(info, k)).to_bytes(4, "big").decode() for k in ("ComponentSubType", "ComponentManufacturer")) == unit
            states.append(binascii.unhexlify("".join(info.find("Preset/AuPreset/Buffer").text.split()))); state = plistlib.loads(states[-1]); assert tuple(state[k].to_bytes(4, "big").decode() for k in ("subtype", "manufacturer")) == unit
            shown = {value(p, "ParameterName"): float(value(p, "ParameterValue/Manual")) for p in device.find("ParameterList") if value(p, "ParameterId") != "-1"}
            assert shown["Retune Speed"] == 1 and {"Key", "Scale"} < set(shown), shown  # 1 = the fastest. Without Key and Scale in the panel, jamkey can't set them.
            assert value(v, "DeviceChain/AudioInputRouting/Target") == "AudioIn/External/M0"
        for t in s.iter("AudioTrack"): assert value(t, "DeviceChain/MainSequencer/Recorder/IsArmed") == "false" and value(t, "DeviceChain/Mixer/Speaker/Manual") == "true"
        assert [value(t, "Name/EffectiveName") for t in s.iter("ReturnTrack")] == ["A-Reverb", "B-Delay"]
        assert (value(song, "Transport/LoopOn"), value(song, "Transport/LoopStart"), value(song, "Transport/LoopLength")) == ("false", "0", "32")  # 8 bars, ready to be switched on
        # Live refuses a set with the same id twice.
        ids = collections.Counter(int(e.get("Id")) for e in s.iter() if re.fullmatch(r"\w*(AutomationTarget|ModulationTarget)|Pointee|ControllerTargets\.\d+", e.tag)); assert max(ids.values()) == 1 and max(ids) < int(value(song, "NextPointeeId"))
        # Public: nothing about whoever made them.
        for x in (text, *(b.decode("utf8", "replace") for b in states)): assert not (leak := re.search(r"/Users/|/Volumes/|/home/|\.adv\b|\.aupreset|\.als\b|@\w", x)), (version, x[leak.start() - 50:leak.end() + 50])

def test_make():
    m = Mac({"tempo": True, "jams": "/Été"}); p = m.make("autotune", "Zoé & \"Al\" <b>'s\n #1", "  Müller\t2  "); assert p == m.sets / "jamkey (AutoTune).als"
    assert names(read(p)) == ["1 Beat", "2 Zoé & \"Al\" <b>'s 1", "3 Müller 2"] and [value(t, "Name/UserName") for t in read(p).iter("AudioTrack")] == ["# Beat", "# Zoé & \"Al\" <b>'s 1", "# Müller 2"]
    assert plain(names(read(p))[2]) == "Müller 2" and m.saved() == {"tempo": True, "jams": "/Été", "template": "jamkey (AutoTune)"}, m.saved()
    was = p.read_bytes(); assert m.make("autotune").name == "jamkey (AutoTune) 2.als" and m.make("autotune", "A").name == "jamkey (AutoTune) 3.als" and p.read_bytes() == was  # never over another one
    assert m.saved()["template"] == "jamkey (AutoTune)"  # the one already chosen stays
    m = Mac({"template": "Gone"}); m.make("artist"); assert m.saved() == {"template": "Gone"}
    m = Mac(); p = m.make("advanced", "", "Sam", ""); assert names(read(p)) == ["1 Beat", "2 Sam"] and m.saved() == {"template": "jamkey (AutoTune Advanced)"}  # one voice, and no settings yet
    assert len(list(read(p).iter("AuPluginDevice"))) == 1 and len(list(read(p).iter("ReturnTrack"))) == 2
    assert names(read(Mac().make("artist", " ", "##"))) == ["1 Beat", "2 Voice 1", "3 Voice 2"]
    assert names(read(Mac().make("artist", "é" * 500, unicodedata.normalize("NFD", "Zoé")))) == ["1 Beat", "2 " + "é" * 40, "3 Zoé"]
    assert names(read(Mac().make("artist", "Voice 2", r"\1 \g<0>"))) == ["1 Beat", "2 Voice 2", r"3 \1 \g<0>"]

def test_wrong():
    m = Mac()
    for args in ((), ("make",), ("make", "x"), ("make", "../autotune"), ("make", "autotune", "a", "b", "c"), ("found", "x")): r = m.run(*args); assert r.returncode == 2 and not r.stdout and "newtemplate.py" in r.stderr, r
    assert not m.sets.exists() and not m.settings.exists()
    m.sets.mkdir(parents=True); m.sets.chmod(0o500); r = m.run("make", "autotune"); m.sets.chmod(0o700); assert r.returncode == 1 and not r.stdout and "couldn't be made" in r.stderr and not m.settings.exists(), r
    m.settings = m.tmp / "gone/settings.json"; r = m.run("make", "autotune"); assert r.returncode == 0 and pathlib.Path(r.stdout[:-1]).exists() and "couldn't be chosen" in r.stderr, r  # it's there all the same

def test_found():
    tmp = pathlib.Path(tempfile.mkdtemp()); newtemplate.COMPONENTS = (str(tmp / "all"), str(tmp / "mine"), str(tmp / "none"))
    def add(folder, name, info): (p := tmp / folder / f"{name}.component/Contents").mkdir(parents=True); (p / "Info.plist").write_bytes(info if isinstance(info, bytes) else plistlib.dumps(info))
    def unit(subtype, manufacturer): return {"AudioComponents": [{"subtype": subtype, "manufacturer": manufacturer, "type": "aufx"}]}
    assert newtemplate.found() == []
    add("all", "Broken", b"<plist><"); add("all", "Empty", b""); add("all", "Old", {"CFBundleName": "Old"}); add("all", "Odd", {"AudioComponents": 3}); (tmp / "all/Nothing.component").mkdir(); add("all", "Other", unit("Core", "Else")); assert newtemplate.found() == []
    add("all", "Artist", unit("ATxL", "VST ")); add("mine", "Renamed", unit("Advn", "Antr")); add("mine", "Artist", unit("ATxL", "VST ")); assert newtemplate.found() == ["advanced", "artist"]
    add("mine", "AutoTune", unit("Core", "Antr")); assert newtemplate.found() == ["advanced", "autotune", "artist"]
    r = Mac().run("found"); assert r.returncode == 0 and not r.stderr and set(r.stdout.split()) <= set(newtemplate.VERSIONS), r

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok  ", n)
