"""jamkey control script for Ableton Live: sets Key and Scale on every AutoTune in the set, and the tempo."""
import json
import os
import socket
import subprocess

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


class jamkey(ControlSurface):
    def __init__(self, c_instance):
        super().__init__(c_instance)
        self._socket = self._helper = None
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
        while self._socket:
            try:
                data, sender = self._socket.recvfrom(1024)
            except OSError:
                return
            try:
                request = json.loads(data)
                if request.get("ask") == "armed":  # who is singing, for the jam's log
                    answer = {"armed": [t.name for t in self.song().tracks if t.can_be_armed and t.arm]}
                elif "tempo" in request:
                    self.song().tempo = min(999.0, max(20.0, float(request["tempo"])))
                    self.log_message("jamkey set the tempo to %s" % request["tempo"])
                    answer = {"tempo": self.song().tempo}
                else:
                    answer = {"voices": self._set_key(request["root"], request["mode"])}
                self._socket.sendto(json.dumps(answer).encode(), sender)
            except Exception as e:
                self.log_message("jamkey error: %r" % e)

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
