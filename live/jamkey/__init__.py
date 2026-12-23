"""jamkey control script for Ableton Live: sets Key and Scale on every AutoTune in the set, and the tempo.

Only in a new set, never saved: a saved one is someone's work, and jamkey changes nothing in it. It also arms the singer's track, and fills the projects that jamkey makes from a jam or a beat.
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
# Order of the first entries in the Scale menu of AutoTune and AutoTune Advanced.
SCALES = {"chromatic": 0, "major": 1, "minor": 2}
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


def set_menu(param, label, position):
    """Set a plug-in menu parameter to the entry showing this label.

    Until a plug-in's window has been opened, Live may show "2" instead of "Minor". In that case use the
    entry's known position in AutoTune's menu.
    """
    if param.max > 1:
        values = [float(v) for v in range(int(param.min), int(param.max) + 1)]
    else:  # plug-ins that squeeze the menu into 0..1
        values = [v / 200.0 for v in range(201)]
    labels = [param.str_for_value(v).strip().lower() for v in values]
    if label.lower() in labels:
        param.value = values[labels.index(label.lower())]
    elif param.max > 1 and all(l.replace(".", "", 1).isdigit() for l in labels):
        param.value = float(position)
    else:
        return False
    return True


def is_autotune(device):
    return "PluginDevice" in device.class_name and {"Key", "Scale"} <= {p.name for p in device.parameters}


class jamkey(ControlSurface):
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
            self.log_message("jamkey changes nothing in the saved set %s" % self.song().file_path if self._saved() else "jamkey follows YouTube in this new set")
            self._filling = self._fill()
        if self._filling:
            try:
                next(self._filling)
            except StopIteration:
                self._filling = None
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
                    answer = {"singers": self._singers(), "project": self._saved()}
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
        return os.path.splitext(os.path.basename(self.song().file_path or ""))[0] or None

    def _project(self):
        """What jamkey.json says, if the open set is in a project that jamkey made."""
        path = self.song().file_path
        try:
            with open(os.path.join(os.path.dirname(path), "jamkey.json")) as f:
                plan = json.load(f)
            return plan if path and plan["title"] else None
        except (OSError, ValueError, KeyError):
            return None

    def _project_language(self):
        return (self._project() or {}).get("lang") or mac_language()  # an older jamkey made it

    def _fill(self):
        """Add the beat and the voices to a project made by jamkey. One step at a time: Live needs a moment after each."""
        plan, song = self._project(), self.song()
        if not plan:
            return
        folder = os.path.dirname(song.file_path)
        if os.path.basename(song.file_path) != plan["set"] or os.path.getsize(song.file_path) != plan["size"] or any(t.arrangement_clips for t in song.tracks if t.has_audio_input):
            return  # saved since: it's the user's now
        language = self._project_language()
        self.show_message(say(language, "jamkey is adding the beat and the voices..." if plan["clips"] else "jamkey is adding the beat..."))
        song.tempo = tempo = float(plan["bpm"] or 120)
        for _ in range(50):  # plug-ins may still be loading
            key = plan["key"]
            if self._set_key(key and key["root"], key["mode"] if key else "chromatic", language):
                break
            yield
        voices = {t.name: t for t in self._voices()}
        audio = [t for t in song.tracks if t.has_audio_input]
        first = next(iter(voices.values()), audio[-1])
        beat = next((t for t in audio if t.name not in voices), audio[0])
        clip = beat.create_audio_clip(os.path.join(folder, plan["beat"]), 0.0)
        clip.warping = False
        clip.name = plan["title"]
        yield
        takes = {}
        for c in plan["clips"]:
            takes.setdefault(c["singer"], set()).add(c["take"])
        lanes = {}
        far = (plan["beatSeconds"] + 60) * tempo / 60
        for c in plan["clips"]:
            track, path, at = voices.get(c["singer"], first), os.path.join(folder, c["file"]), c["at"] * tempo / 60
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
        song.current_song_time = 0.0
        view = Live.Application.get_application().view
        view.show_view("Arranger")
        view.focus_view("Arranger")
        self.show_message(say(language, "jamkey: {title}, {count} clips. Save the set to keep it." if plan["clips"] else "jamkey: {title}. Save the set to keep it.",
                              title=plan["title"], count=len(plan["clips"]) + 1))
        self.log_message("jamkey filled %s" % song.file_path)

    def _set_key(self, root, mode, language=None):
        song, voices = self.song(), 0
        for track in list(song.tracks) + list(song.return_tracks):
            for device in all_devices(track.devices):
                if "PluginDevice" not in device.class_name:
                    continue
                params = {p.name: p for p in device.parameters}
                if "Key" not in params or "Scale" not in params:
                    continue
                done = set_menu(params["Scale"], mode, SCALES[mode])
                if root is not None:
                    done = set_menu(params["Key"], NAMES[root], root) and done
                voices += bool(done)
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
