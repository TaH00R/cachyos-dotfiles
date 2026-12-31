"""See whether the microphone hears you, and who is listening."""

import subprocess
import tempfile
import threading
import time
from array import array
from collections import deque
from math import log10
from pathlib import Path

from common import ToolError, action, checkpoint, column, field, row, run
from sound import TOP, defaults, inputs, label, labels, level, pactl, percent, program

RATE = 16000
QUIET = -60.0  # dB. Everything below counts as silence.


class Listener:
    """Reads the microphone while the page is open, and never otherwise."""

    def __init__(self):
        self.process, self.device = None, ""
        self.points, self.peak, self.asked = deque(maxlen=60), QUIET, 0

    @property
    def on(self):
        return self.process is not None and self.process.poll() is None

    def start(self, device):
        self.stop()
        self.device, self.asked, self.peak = device, time.monotonic(), QUIET
        self.points.clear()
        self.process = subprocess.Popen(
            ["pw-record", "--target", device, "--rate", str(RATE), "--channels", "1", "--format", "s16", "--raw",
             "-P", "{ node.name = personal.meter application.name = \"Microphone meter\" }", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        threading.Thread(target=self.read, args=(self.process,), daemon=True).start()

    def read(self, process):
        while data := process.stdout.read(RATE // 10 * 2):
            samples = array("h", data[:len(data) // 2 * 2])
            top = max(max(samples), -min(samples), 1)
            self.peak = max(self.peak, 20 * log10(top / 32768))
            if time.monotonic() - self.asked > 4:  # The page is no longer shown.
                process.terminate()
        process.wait()

    def take(self):
        """The loudest moment since the last time this was asked."""
        self.asked = time.monotonic()
        peak, self.peak = max(self.peak, QUIET), QUIET
        self.points.append(round(peak - QUIET, 1))
        return peak

    def stop(self):
        if self.process:
            self.process.terminate()
            self.process = None


listener = Listener()


def load(opts):
    main = defaults()[1]
    rows = []
    mics = inputs()
    for d in mics:
        volume = level(d)
        used = d["name"] == main
        rows.append(row(
            "mic:" + d["name"], {"name": label(d), "about": "In use" if used else "", "bar": "", "value": "Muted" if d["mute"] else f"{volume}%"},
            {"bar": volume / TOP * 100, "name": f"0{not used}{label(d)}"}, "warn" if d["mute"] else "ok" if used else "", [],
            (["stop"] if listener.on and listener.device == d["name"] else ["start"]) + ["unmute" if d["mute"] else "mute", "set", "try"],
            {"value": str(volume)}))
    names = {d["index"] for d in mics}
    for stream in pactl("source-outputs"):
        if stream["properties"].get("node.name", "").startswith("personal.") or stream.get("source") not in names:
            continue
        rows.append(row(f"app:{stream['index']}", {"name": program(stream), "about": "Is listening now", "bar": "", "value": ""},
                        {"bar": -1, "name": "1" + program(stream)}, "warn", [], ["end"]))
    listening = sum(r["id"].startswith("app:") for r in rows)
    page = {
        "columns": [column("name", "Microphone or program"), column("about", "", 180),
                    column("bar", "Volume", 230, bar=True, slide="slide"), column("value", "", 80, right=True)],
        "rows": rows, "filters": [], "order": ["name", False], "activate": ["start", "stop"], "refresh": 2000,
        "actions": {"start": action("Show level"), "stop": action("Stop"), "mute": action("Mute"), "unmute": action("Unmute"),
                    "set": action("Set volume", form=[field("value", "Volume in %", f"0 to {TOP}")]),
                    "try": action("Record 4 seconds and play", "Speak after you press the button. The recording is played back, "
                                  "then deleted."),
                    "end": action("Stop listening", "Cut {name} off from the microphone? It may ask for it again.")},
        "summary": f"{listening} program{'s are' if listening != 1 else ' is'} listening" if listening else "No program is listening",
    }
    if listener.on:
        peak = listener.take()
        word = "Too loud" if peak > -1 else "Good" if peak > -30 else "Quiet" if peak > -50 else "Silence"
        page["cards"] = [{"name": "Level", "value": word, "detail": f"{peak:.0f} dB. Speech is best between -20 and -6",
                          "history": list(listener.points), "top": -QUIET}]
        page["refresh"] = 250
    return page


def detail(id):
    kind, _, name = id.partition(":")
    if kind == "app":
        s = next((s for s in pactl("source-outputs") if str(s["index"]) == name), None)
        return {"lines": [["Program", program(s)], ["Process", s["properties"].get("application.process.id", "Unknown")]] if s else []}
    d = next((d for d in inputs() if d["name"] == name), None)
    return {"lines": [["Full name", d["description"]]] if d else [],
            "text": "The level is only read while you watch it. Nothing is saved."}


def act(name, id, form):
    kind, _, device = id.partition(":")
    if name == "end" and kind == "app":
        stream = next((s for s in pactl("source-outputs") if str(s["index"]) == device), None)
        if not stream:
            return "It stopped listening already"
        run("pw-cli", "destroy", stream["properties"]["object.id"])
        return "Cut off"
    if device not in {d["name"] for d in inputs()}:
        raise ToolError("That microphone is gone")
    if name == "start":
        listener.start(device)
        time.sleep(0.4)
        return "Say something"
    if name == "stop":
        listener.stop()
        return "Stopped"
    if name in ("mute", "unmute"):
        run("pactl", "set-source-mute", device, "1" if name == "mute" else "0")
        return "Muted" if name == "mute" else "Unmuted"
    if name in ("slide", "set"):
        run("pactl", "set-source-volume", device, f"{percent(form)}%")
        return f"{percent(form)}%"
    if name == "try":
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "try.wav"
            process = subprocess.Popen(["pw-record", "--target", device, "--channels", "1", str(path)], stderr=subprocess.DEVNULL)
            try:
                for left in range(40, 0, -1):
                    checkpoint(f"Speak now: {left / 10:.0f}")
                    time.sleep(0.1)
            finally:
                process.send_signal(2)
                process.wait(5)
            checkpoint("Playing it back")
            run("pw-play", str(path), timeout=20)
        return "That is how you sound"
    raise ToolError("Unknown action")
