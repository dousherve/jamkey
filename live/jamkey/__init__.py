"""jamkey control script for Ableton Live: sets Key and Scale on every AutoTune in the set, and the tempo.

Only in a new set, never saved: a saved one is someone's work, and jamkey changes nothing in it. Nor in one that Live recovered after a crash. It also arms the singer's track, and fills the projects that jamkey makes from a jam or a beat.
"""
import json
import os
import re
import socket
import subprocess
import traceback

import Live
from _Framework.ControlSurface import ControlSurface

PORT = 47811
HOME = os.path.expanduser("~/Library/Application Support/jamkey")
# The Scale menus we know, by plug-in: how they start, and their last position.
SCALES = {
    "AutoTune": (["chromatic", "major", "minor"], 14),
    "AutoTune Advanced": (["chromatic", "major", "minor"], 39),
    "Auto-Tune Artist": (["major", "minor", "chromatic"], 28),
}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
# What Live shows. The language comes with each request, and with each project. Live's log stays in English.
FRENCH = {
    "jamkey could not start: {why}": "jamkey n'a pas pu démarrer : {why}",
    "jamkey: {key} on {count} voice": "jamkey : {key} sur {count} voix",
    "jamkey: {key} on {count} voices": "jamkey : {key} sur {count} voix",
    "Chromatic": "Chromatique",
    "{note} Major": "{note} majeur",
    "{note} Minor": "{note} mineur",
    "jamkey is adding the beat and the voices...": "jamkey ajoute la prod et les voix…",
    "jamkey is adding the beat...": "jamkey ajoute la prod…",
    "jamkey: {title}. Save the set to keep it.": "jamkey : {title}. Enregistre le set pour le garder.",
    "jamkey: {title}, {count} clips. Save the set to keep it.": "jamkey : {title}, {count} clips. Enregistre le set pour le garder.",
    "jamkey couldn't finish this project. The audio is in its Samples folder.": "jamkey n'a pas pu finir ce projet. L'audio est dans son dossier Samples.",
    "jamkey added nothing: this project already has clips. The audio is in its Samples folder.": "jamkey n'a rien ajouté : ce projet a déjà des clips. L'audio est dans son dossier Samples.",
    "Take {number}": "Prise {number}",
}
FRENCH_NOTES = {"C": "Do", "D": "Ré", "E": "Mi", "F": "Fa", "G": "Sol", "A": "La", "B": "Si"}


def say(language, words, **values):
    if values.get("note"):  # G# is shown as G♯, or Sol♯ in French
        note = values["note"]
        values["note"] = (FRENCH_NOTES[note[0]] if language == "fr" else note[0]) + note[1:].replace("#", "♯")
    if language == "fr":
        words = re.sub(r" (?=[?!:;»])|(?<=«) ", "\u00a0", FRENCH[words])
    return words.format(**values)


def mac_language():
    """For what nobody asked for."""
    try:
        first = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        first = ""
    return "fr" if re.match(r'\(\s*"?fr\b', first) else "en"


def create_instance(c_instance):
    return jamkey(c_instance)


def all_devices(devices):
    for device in devices:
        yield device
        if device.can_have_chains:
            for chain in device.chains:
                yield from all_devices(chain.devices)


def menu_value(param, wanted, position, last):
    """The value of a plug-in menu parameter for the entry showing one of the wanted labels. None while it can't be told.

    Until a plug-in's window has been opened, Live may show "2" or "0.07" instead of "Minor". In that case use the
    entry's position, but only in a menu we know (last isn't None): another version may have it somewhere else.
    """
    if param.max > 1:
        values = [float(v) for v in range(int(param.min), int(param.max) + 1)]
    else:  # plug-ins that squeeze the menu into 0..1
        values = [v / 200.0 for v in range(201)]
    labels = [param.str_for_value(v).strip() for v in values]
    if found := [v for v, shown in zip(values, labels) if shown in wanted]:
        return found[len(found) // 2]  # squeezed, an entry has several values: the middle one is far from its neighbours
    if last and param.max in (1, last) and all(l.replace(".", "", 1).isdigit() for l in labels):
        return position * param.max / last


def is_autotune(device):
    return "PluginDevice" in device.class_name and {"Key", "Scale"} <= {p.name for p in device.parameters}


def menus(device, root, mode):
    """What to change in this AutoTune: [(parameter, value)]"""
    params = {p.name: p for p in device.parameters}
    scales, last = SCALES.get(device.class_display_name, ([mode], None))
    found = [(params["Scale"], menu_value(params["Scale"], [mode.capitalize()], scales.index(mode), last))]
    if root is not None:
        note = [NAMES[root], NAMES[(root + 1) % 12] + "b"]  # the same menu says D# or Eb, depending on the scale
        found.append((params["Key"], menu_value(params["Key"], note, root, last and 11)))
    return found


class jamkey(ControlSurface):
    _key = None  # the last one set: (root, mode)
    _recovered = False  # no file, but there was sound in it when it opened
    _beat = None  # the beat of the open project, if jamkey made it and it's ready: nothing left to add

    def __init__(self, c_instance):
        super().__init__(c_instance)
        self._socket = self._helper = self._filling = None
        self._ticks = 0
        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._socket.setblocking(False)
            self._socket.bind(("127.0.0.1", PORT))
            log = open(os.path.join(HOME, "helper.log"), "w")
            self._helper = subprocess.Popen(
                [os.path.join(HOME, "venv/bin/python"), os.path.join(HOME, "helper/server.py")],
                stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=HOME)
            self.log_message("jamkey ready, helper pid %s" % self._helper.pid)
        except Exception as e:
            self.log_message("jamkey could not start: %r" % e)
            self.show_message(say(mac_language(), "jamkey could not start: {why}", why=e))

    def update_display(self):
        super().update_display()
        self._ticks += 1
        if self._ticks < 10:
            return
        if self._ticks == 10:  # a second after the set has opened
            self._recovered = not self.song().file_path and self._has_sound()
            self.log_message("jamkey changes nothing in the saved set %s" % (self.song().file_path or "that Live recovered") if self._saved() else "jamkey follows YouTube in this new set")
            self._filling = self._fill()
        if self._filling:
            try:
                next(self._filling)
            except StopIteration:
                self._filling = None
                self._ready_for_you()  # there was nothing to add
            except Exception:
                self._filling = None
                self.log_message("jamkey couldn't fill the project: " + traceback.format_exc())
                self.show_message(say(self._project_language(), "jamkey couldn't finish this project. The audio is in its Samples folder."))
        while self._socket:
            try:
                data, sender = self._socket.recvfrom(1024)
            except OSError:
                return
            try:
                request = json.loads(data)
                if request.get("ask") == "singers":
                    answer = {"singers": self._singers(), "project": self._saved(), "open": self._beat}
                elif self._saved():  # it has its own key and tempo, and its own tracks to record on
                    answer = {"singers": self._singers(), "voices": 0, "tempo": 0, "project": self._saved()}
                elif "arm" in request:
                    for track in self._voices():
                        track.arm = track.name == request["arm"]
                    answer = {"singers": self._singers()}
                elif "tempo" in request:
                    self.song().tempo = min(999.0, max(20.0, float(request["tempo"])))
                    self.log_message("jamkey set the tempo to %s" % request["tempo"])
                    answer = {"tempo": self.song().tempo}
                else:
                    answer = {"voices": self._set_key(request["root"], request["mode"], request.get("lang"))}
                self._socket.sendto(json.dumps(answer).encode(), sender)
            except Exception as e:
                self.log_message("jamkey error: %r" % e)

    def _voices(self):
        return [t for t in self.song().tracks if t.can_be_armed and any(is_autotune(d) for d in all_devices(t.devices))]

    def _singers(self):
        return [{"name": t.name, "armed": bool(t.arm)} for t in self._voices()]

    def _saved(self):
        """The name of the open set, or None if it's a new one that was never saved."""
        return os.path.splitext(os.path.basename(self.song().file_path or ""))[0] or ("Untitled" if self._recovered else None)

    def _has_sound(self):
        """Whether there's an audio clip in the set. After a crash, Live may recover a project without its file: that's how we know. In doubt, there's one."""
        try:
            for t in self.song().tracks:
                if t.is_foldable:
                    continue  # a group has no clips of its own
                clips = [c for lane in (t, *getattr(t, "take_lanes", ())) for c in lane.arrangement_clips] + [s.clip for s in t.clip_slots if s.has_clip]
                if any(c.is_audio_clip for c in clips):
                    return True
            return False
        except Exception as e:
            self.log_message("jamkey couldn't look for clips: %r" % e)
            return True

    def _project(self):
        """What jamkey.json says, if the open set is in a project that jamkey made."""
        path = self.song().file_path or ""
        try:
            with open(os.path.join(os.path.dirname(path), "jamkey.json")) as f:
                plan = json.load(f)
            return plan if path and plan["title"] else None
        except (OSError, ValueError, KeyError):
            return None

    def _ready_for_you(self):
        """YouTube pauses the beat then."""
        self._beat = (self._project() or {}).get("id")

    def _project_language(self):
        return (self._project() or {}).get("lang") or mac_language()  # an older jamkey made it

    def _fill(self):
        """Add the beat and the voices to a project made by jamkey. One step at a time: Live needs a moment after each."""
        plan, song = self._project(), self.song()
        if not plan:
            return
        path, language = song.file_path, self._project_language()
        folder = os.path.dirname(path)

        def ours():
            try:
                # Not by comparing names: Live may spell "É" in two characters, and jamkey in one.
                return song.file_path == path and os.path.samefile(path, os.path.join(folder, plan["set"])) and os.path.getsize(path) == plan["size"]
            except OSError:
                return False
        if not ours():
            return  # saved since: it's the user's now
        if any(t.arrangement_clips for t in song.tracks if t.has_audio_input):
            self.show_message(say(language, "jamkey added nothing: this project already has clips. The audio is in its Samples folder."))
            self.log_message("jamkey left %s alone: it already has clips" % path)
            return
        self.show_message(say(language, "jamkey is adding the beat and the voices..." if plan["clips"] else "jamkey is adding the beat..."))
        song.tempo = tempo = float(plan["bpm"] or 120)
        key = (plan["key"]["root"], plan["key"]["mode"]) if plan["key"] else (None, "chromatic")
        ready, calm = [], 0
        for left in range(50, 0, -1):  # plug-ins may still be loading, one after the other: go on after a second without a new one
            now = self._ready(ready, *key)
            ready, calm = now, calm + 1 if len(now) == len(ready) else 0
            if ready and calm == 10:
                break
            yield
        if not ours():
            return
        self._set_key(*key, language)
        voices = {t.name: t for t in self._voices()}
        audio = [t for t in song.tracks if t.has_audio_input]
        first = next(iter(voices.values()), audio[-1])
        beat = next((t for t in audio if t.name not in voices), audio[0])
        begin = plan.get("start", 0) * tempo / 60  # so that the beat's first "1" is on a bar line. An older jamkey didn't say
        clip = beat.create_audio_clip(os.path.join(folder, plan["beat"]), begin)
        clip.warping = False
        clip.name = plan["title"]
        yield
        takes = {}
        for c in plan["clips"]:
            takes.setdefault(c["singer"], set()).add(c["take"])
        lanes = {}
        far = begin + (plan["beatSeconds"] + 60) * tempo / 60
        for c in plan["clips"]:
            track, path, at = voices.get(c["singer"], first), os.path.join(folder, c["file"]), begin + c["at"] * tempo / 60
            # Live first guesses a tempo and a length. Set it right further away, where it can't cut other clips.
            clip = track.create_audio_clip(path, far)
            clip.warping = False
            clip.name = say(language, "Take {number}", number=c["take"])
            yield
            yield
            track.duplicate_clip_to_arrangement(clip, at)
            yield
            track.delete_clip(clip)
            if len(takes[c["singer"]]) > 1:
                lane = lanes.get((track.name, c["take"]))
                if not lane:
                    lane = lanes[track.name, c["take"]] = track.create_take_lane()
                    lane.name = say(language, "Take {number}", number=c["take"])
                clip = lane.create_audio_clip(path, at)
                clip.warping = False
                clip.name = say(language, "Take {number}", number=c["take"])
            yield
        song.current_song_time = begin
        view = Live.Application.get_application().view
        view.show_view("Arranger")
        view.focus_view("Arranger")
        self.show_message(say(language, "jamkey: {title}, {count} clips. Save the set to keep it." if plan["clips"] else "jamkey: {title}. Save the set to keep it.",
                              title=plan["title"], count=len(plan["clips"]) + 1))
        self.log_message("jamkey filled %s" % song.file_path)
        self._ready_for_you()
        for _ in range(left + 300):  # an AutoTune that took even longer, on an old Mac
            yield
            if not ours():
                return
            now = self._ready(ready, *key)
            self._tune([d for d in now if d not in ready], *key)
            ready = now

    def _autotunes(self):
        song = self.song()
        return [d for t in [*song.tracks, *song.return_tracks] for d in all_devices(t.devices) if is_autotune(d)]

    def _ready(self, known, root, mode):
        """The AutoTunes that have loaded enough to be set. known: those that already had."""
        def loaded(device):
            try:
                return all(value is not None for _, value in menus(device, root, mode))
            except Exception:
                return False
        return [d for d in self._autotunes() if d in known or loaded(d)]

    def _tune(self, devices, root, mode):
        """Set these AutoTunes. Returns how many could be."""
        voices = 0
        for device in devices:
            try:
                found = menus(device, root, mode)
                if any(value is None for _, value in found):
                    continue  # a new key in the old scale would be a wrong one
                for param, value in found:
                    param.value = value
                voices += 1
            except Exception as e:  # Live refuses, for instance when a macro controls it: the others still follow
                self.log_message("jamkey couldn't set an AutoTune: %r" % e)
        return voices

    def _set_key(self, root, mode, language=None):
        song, voices = self.song(), self._tune(self._autotunes(), root, mode)
        if not voices and self._key == (root, mode):
            return 0  # asked again every few seconds until there's an AutoTune: a scale chosen by hand stays
        self._key = root, mode
        key = lambda language: say(language, "Chromatic" if root is None else "{note} Minor" if mode == "minor" else "{note} Major", note=root is not None and NAMES[root])
        if root is not None:
            song.root_note, song.scale_name = root, mode.capitalize()
        self.show_message(say(language, "jamkey: {key} on {count} voice" if voices == 1 else "jamkey: {key} on {count} voices", key=key(language), count=voices))
        self.log_message("jamkey set %s on %d" % (key("en"), voices))
        return voices

    def disconnect(self):
        if self._socket:
            self._socket.close()
            self._socket = None
        if self._helper:
            self._helper.terminate()
            self._helper = None
        super().disconnect()
