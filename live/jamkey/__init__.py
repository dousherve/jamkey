"""jamkey control script for Ableton Live: sets Key and Scale on every AutoTune in the set, and the tempo.

It also arms the singer's track, and fills the projects that jamkey makes from a jam.
"""
import json
import os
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
            self.show_message("jamkey could not start: %s" % e)

    def update_display(self):
        super().update_display()
        self._ticks += 1
        if self._ticks == 10:  # a second after the set has opened
            self._filling = self._fill()
        if self._filling:
            try:
                next(self._filling)
            except StopIteration:
                self._filling = None
            except Exception:
                self._filling = None
                self.log_message("jamkey couldn't fill the project: " + traceback.format_exc())
                self.show_message("jamkey couldn't finish this project. The audio is in its Samples folder.")
        while self._socket:
            try:
                data, sender = self._socket.recvfrom(1024)
            except OSError:
                return
            try:
                request = json.loads(data)
                if request.get("ask") == "singers":
                    project = self._project()
                    answer = {"singers": self._singers(), "project": project and project["title"]}
                elif "arm" in request:
                    for track in self._voices():
                        track.arm = track.name == request["arm"]
                    answer = {"singers": self._singers()}
                elif self._project():  # a finished project has its own key and tempo
                    answer = {"voices": 0, "tempo": 0, "project": self._project()["title"]}
                elif "tempo" in request:
                    self.song().tempo = min(999.0, max(20.0, float(request["tempo"])))
                    self.log_message("jamkey set the tempo to %s" % request["tempo"])
                    answer = {"tempo": self.song().tempo}
                else:
                    answer = {"voices": self._set_key(request["root"], request["mode"])}
                self._socket.sendto(json.dumps(answer).encode(), sender)
            except Exception as e:
                self.log_message("jamkey error: %r" % e)

    def _voices(self):
        return [t for t in self.song().tracks if t.can_be_armed and any(is_autotune(d) for d in all_devices(t.devices))]

    def _singers(self):
        return [{"name": t.name, "armed": bool(t.arm)} for t in self._voices()]

    def _project(self):
        """What jamkey.json says, if the open set is in a project that jamkey made."""
        path = self.song().file_path
        try:
            with open(os.path.join(os.path.dirname(path), "jamkey.json")) as f:
                plan = json.load(f)
            return plan if path and plan["title"] else None
        except (OSError, ValueError, KeyError):
            return None

    def _fill(self):
        """Add the beat and the voices to a project made by jamkey. One step at a time: Live needs a moment after each."""
        plan, song = self._project(), self.song()
        if not plan:
            return
        folder = os.path.dirname(song.file_path)
        if os.path.basename(song.file_path) != plan["set"] or os.path.getsize(song.file_path) != plan["size"] or any(t.arrangement_clips for t in song.tracks if t.has_audio_input):
            return  # saved since: it's the user's now
        self.show_message("jamkey is adding the beat and the voices...")
        song.tempo = tempo = float(plan["bpm"] or 120)
        for _ in range(50):  # plug-ins may still be loading
            key = plan["key"]
            if self._set_key(key and key["root"], key["mode"] if key else "chromatic"):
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
            clip.name = "Take %d" % c["take"]
            yield
            yield
            track.duplicate_clip_to_arrangement(clip, at)
            yield
            track.delete_clip(clip)
            if len(takes[c["singer"]]) > 1:
                lane = lanes.get((track.name, c["take"]))
                if not lane:
                    lane = lanes[track.name, c["take"]] = track.create_take_lane()
                    lane.name = "Take %d" % c["take"]
                clip = lane.create_audio_clip(path, at)
                clip.warping = False
                clip.name = "Take %d" % c["take"]
            yield
        song.current_song_time = 0.0
        view = Live.Application.get_application().view
        view.show_view("Arranger")
        view.focus_view("Arranger")
        self.show_message("jamkey: %s, %d clips. Save the set to keep it." % (plan["title"], len(plan["clips"]) + 1))
        self.log_message("jamkey filled %s" % song.file_path)

    def _set_key(self, root, mode):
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
        label = "Chromatic" if root is None else "%s %s" % (NAMES[root], mode.capitalize())
        if root is not None:
            song.root_note, song.scale_name = root, mode.capitalize()
        self.show_message("jamkey: %s on %d voice%s" % (label, voices, "" if voices == 1 else "s"))
        self.log_message("jamkey set %s on %d" % (label, voices))
        return voices

    def disconnect(self):
        if self._socket:
            self._socket.close()
            self._socket = None
        if self._helper:
            self._helper.terminate()
            self._helper = None
        super().disconnect()
