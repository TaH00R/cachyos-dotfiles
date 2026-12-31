"""Helpers shared by the audio tools."""

import json

from common import ToolError, run

TOP = 150  # Sliders go this far, in percent.


def pactl(kind):
    try:
        return json.loads(run("pactl", "-f", "json", "list", kind) or "[]")
    except ValueError:
        raise ToolError("The sound system gave no answer") from None


def level(item):
    parts = [int(v["value_percent"].strip().rstrip("%")) for v in (item.get("volume") or {}).values()]
    return max(parts, default=0)


def label(device):
    """What people call it: "Speaker", not the name of the chip."""
    port = next((p for p in device.get("ports") or [] if p["name"] == device.get("active_port")), None)
    text = device.get("description") or device["name"]
    if not port or port["description"] in text and len(text) < 40:
        return text
    return port["description"]


def plugged(device):
    port = next((p for p in device.get("ports") or [] if p["name"] == device.get("active_port")), None)
    return not port or port.get("availability") != "not available"


def labels(devices):
    """Unique label -> device, for lists to choose from."""
    found = {}
    for device in devices:
        name, n = label(device), 2
        while name in found:
            name, n = f"{label(device)} ({n})", n + 1
        found[name] = device
    return found


def outputs():
    return pactl("sinks")


def inputs():
    """Microphones; every output also has a source that hears what it plays."""
    return [s for s in pactl("sources") if not s.get("monitor_source") and not s["name"].endswith(".monitor")]


def defaults():
    return run("pactl", "get-default-sink").strip(), run("pactl", "get-default-source").strip()


def program(stream):
    props = stream["properties"]
    return props.get("application.name") or props.get("application.process.binary") or props.get("node.name") or "Unknown"


def percent(form):
    """A volume from a slider or from what was typed."""
    if form.get("slide"):
        return round(float(form["slide"]) * TOP / 100)
    text = (form.get("value") or "").strip().rstrip("%")
    if not text.isdigit() or int(text) > TOP:
        raise ToolError(f"Give a volume from 0 to {TOP}")
    return int(text)
