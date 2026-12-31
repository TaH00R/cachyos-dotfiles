"""Speakers, headphones and microphones."""

import math
import struct
import tempfile
import wave
from pathlib import Path

from common import ToolError, action, column, field, row, run
from sound import TOP, defaults, inputs, label, labels, level, outputs, pactl, percent, plugged

ACTIONS = {
    "default": action("Use this one"), "mute": action("Mute"), "unmute": action("Unmute"),
    "set": action("Set volume", form=[field("value", "Volume in %", f"0 to {TOP}")]),
    "test": action("Play test sound"), "balance": action("Balance", form=[
        field("left", "Left in %", "100"), field("right", "Right in %", "100")]),
}


def load(opts):
    main = defaults()
    rows, actions = [], dict(ACTIONS)
    for kind, title, devices in (("sink", "Output", outputs()), ("source", "Microphone", inputs())):
        for name, d in labels(devices).items():
            if d["name"].startswith("personal."):
                continue
            used, there, volume = d["name"] in main, plugged(d), level(d)
            can = ([] if used else ["default"]) + ["unmute" if d["mute"] else "mute", "set"]
            sides = list(d["volume"].values()) if d.get("volume") else []
            if kind == "sink":
                can += ["test"] + (["balance"] if len(sides) == 2 else [])
            ports = [p for p in d.get("ports") or [] if p.get("availability") != "not available"]
            if len(ports) > 1:
                actions[f"port:{d['name']}"] = action("Connector", form=[field("port", "Use", options=[p["description"] for p in ports])])
                can.append(f"port:{d['name']}")
            rows.append(row(
                f"{kind}:{d['name']}", {"name": name, "kind": title, "bar": "", "value": "Muted" if d["mute"] else f"{volume}%",
                                        "state": "In use" if used else "" if there else "Not plugged in"},
                {"bar": volume / TOP * 100, "name": f"{kind}{not used}{not there}{name}"}, "ok" if used else "" if there else "muted",
                [kind] + (["here"] if there else []), can,
                {"value": str(volume), **({"left": sides[0]["value_percent"].strip().rstrip("%"),
                                           "right": sides[1]["value_percent"].strip().rstrip("%")} if len(sides) == 2 else {})}))
    for card in pactl("cards"):
        modes = {p["description"]: key for key, p in card["profiles"].items() if p.get("available", True)}
        now = card["profiles"].get(card["active_profile"], {}).get("description", card["active_profile"])
        actions[f"profile:{card['name']}"] = action("Mode", form=[field("profile", "Use", options=list(modes))])
        rows.append(row(
            "card:" + card["name"], {"name": card["properties"].get("device.description", card["name"]), "kind": "Sound card",
                                     "bar": "", "value": "", "state": "Off" if now == "Off" else "On"},
            {"bar": -1, "name": "zz" + card["name"]}, "muted" if now == "Off" else "", ["here", "card"], [f"profile:{card['name']}"],
            {"profile": now}))
    return {
        "columns": [column("name", "Device"), column("kind", "Kind", 110), column("bar", "Volume", 230, bar=True, slide="slide"),
                    column("value", "", 70, right=True), column("state", "State", 120)],
        "rows": rows, "actions": actions, "refresh": 2500, "activate": ["default"], "order": ["name", False],
        "filters": [["here", "Connected"], ["sink", "Outputs"], ["source", "Microphones"], ["", "All"]],
        "summary": "The device in use is remembered",
    }


def find(id):
    kind, _, name = id.partition(":")
    item = next((d for d in pactl({"sink": "sinks", "source": "sources", "card": "cards"}[kind]) if d["name"] == name), None)
    if not item:
        raise ToolError("That device is gone")
    return kind, name, item


def detail(id):
    kind, name, d = find(id)
    if kind == "card":
        return {"lines": [["Mode", d["profiles"].get(d["active_profile"], {}).get("description", "")]],
                "text": "Turn a card off if you never use it, such as the sound of a graphics card."}
    return {"lines": [["Full name", d["description"]], ["Format", d["sample_specification"]],
                      ["Connectors", ", ".join(p["description"] for p in d.get("ports") or [])],
                      ["State", {"RUNNING": "Playing", "IDLE": "Waiting", "SUSPENDED": "Asleep"}.get(d["state"], d["state"])]]}


def tone(path):
    """Two soft notes: left, then right."""
    rate = 48000
    with wave.open(str(path), "wb") as file:
        file.setnchannels(2)
        file.setsampwidth(2)
        file.setframerate(rate)
        for side, pitch in ((0, 440), (1, 554)):
            for n in range(int(rate * 0.7)):
                t = n / rate
                value = int(5000 * math.sin(2 * math.pi * pitch * t) * min(1, t * 20, (0.7 - t) * 20))
                file.writeframesraw(struct.pack("<hh", *((value, 0) if side == 0 else (0, value))))


def act(name, id, form):
    kind, device, d = find(id)
    if name.startswith("profile:"):
        mode = next((k for k, p in d["profiles"].items() if p["description"] == form.get("profile")), None)
        if not mode:
            raise ToolError("Choose a mode from the list")
        run("pactl", "set-card-profile", device, mode)
        return "Saved"
    if name.startswith("port:"):
        port = next((p["name"] for p in d["ports"] if p["description"] == form.get("port")), None)
        if not port:
            raise ToolError("Choose a connector from the list")
        run("pactl", f"set-{kind}-port", device, port)
        return "Saved"
    if name == "default":
        run("pactl", f"set-default-{kind}", device)
        return f"Using {label(d)}"
    if name in ("mute", "unmute"):
        run("pactl", f"set-{kind}-mute", device, "1" if name == "mute" else "0")
        return "Muted" if name == "mute" else "Unmuted"
    if name in ("slide", "set"):
        volume = percent(form)
        run("pactl", f"set-{kind}-volume", device, f"{volume}%")
        return f"{volume}%"
    if name == "balance":
        sides = [percent({"value": form.get(side)}) for side in ("left", "right")]
        run("pactl", f"set-{kind}-volume", device, *(f"{v}%" for v in sides))
        return "Saved"
    if name == "test":
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.wav"
            tone(path)
            run("pw-play", "--target", device, str(path), timeout=15)
        return "Muted, so you heard nothing" if d["mute"] else "Did you hear left, then right?"
    raise ToolError("Unknown action")
