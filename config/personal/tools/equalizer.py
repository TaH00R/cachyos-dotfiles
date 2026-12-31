"""The equalizer: a PipeWire filter that sits in front of whatever output is in use."""

import json

from common import STATE, ToolError, attempt, run

FOLDER = STATE / "equalizer"
CHOICES, CONFIG = FOLDER / "equalizer.json", FOLDER / "pipewire.conf"
UNIT, NODE = "personal-equalizer.service", "personal.equalizer"
BANDS = [31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
LIMIT = 12
PRESETS = {
    "Flat": [0] * 10, "Bass": [6, 5, 4, 2, 0, 0, 0, 0, 0, 0], "Treble": [0, 0, 0, 0, 0, 0, 2, 4, 5, 6],
    "Voice": [-6, -4, -2, 0, 2, 4, 4, 3, 1, 0], "Bass and treble": [5, 4, 2, 0, -2, -2, 0, 2, 4, 5],
    "Laptop speakers": [-8, -4, 2, 3, 1, 0, 1, 2, 3, 3], "Night": [-6, -5, -3, 0, 1, 2, 2, 1, -1, -2],
}


def choices():
    try:
        return {"gains": [0] * 10, "own": {}, **json.loads(CHOICES.read_text())}
    except (OSError, ValueError):
        return {"gains": [0] * 10, "own": {}}


def store(data):
    FOLDER.mkdir(parents=True, exist_ok=True)
    CHOICES.write_text(json.dumps(data, indent=1))


def before(gains):
    """Turned down by the largest boost, so loud parts are not cut off."""
    return round(10 ** (-max(0, *gains) / 20), 4)


def config(gains):
    kinds = ["bq_lowshelf"] + ["bq_peaking"] * 8 + ["bq_highshelf"]
    nodes = [f'{{ type = builtin name = pre label = linear control = {{ "Mult" = {before(gains)} "Add" = 0.0 }} }}']
    nodes += [f'{{ type = builtin name = band{i} label = {kind} control = {{ "Freq" = {freq}.0 "Q" = {0.7 if "shelf" in kind else 1.41} '
              f'"Gain" = {float(gain)} }} }}' for i, (kind, freq, gain) in enumerate(zip(kinds, BANDS, gains))]
    links = ['{ output = "pre:Out" input = "band0:In" }'] \
        + [f'{{ output = "band{i}:Out" input = "band{i + 1}:In" }}' for i in range(9)]
    line = "\n                    "
    return f"""# Made by the equalizer in Sound and screen tools.
context.properties = {{ log.level = 0 }}
context.spa-libs = {{
    audio.convert.* = audioconvert/libspa-audioconvert
    support.*       = support/libspa-support
}}
context.modules = [
    {{ name = libpipewire-module-rt args = {{ }} flags = [ ifexists nofail ] }}
    {{ name = libpipewire-module-protocol-native }}
    {{ name = libpipewire-module-client-node }}
    {{ name = libpipewire-module-adapter }}
    {{ name = libpipewire-module-filter-chain
        args = {{
            node.description = "Equalizer"
            media.name       = "Equalizer"
            filter.graph = {{
                nodes = [
                    {line.join(nodes)}
                ]
                links = [
                    {line.join(links)}
                ]
            }}
            audio.channels = 2
            audio.position = [ FL FR ]
            capture.props = {{
                node.name         = "{NODE}"
                media.class       = Audio/Sink
                # WirePlumber puts it in front of the output in use, whichever that is.
                filter.smart      = true
                filter.smart.name = "{NODE}"
            }}
            playback.props = {{
                node.name    = "{NODE}.output"
                node.passive = true
            }}
        }}
    }}
]
"""


def node():
    """The number of the running equalizer, or nothing."""
    for item in json.loads(attempt("pw-dump", default="[]") or "[]"):
        if item["type"].endswith(":Node") and item["info"]["props"].get("node.name") == NODE:
            return item["id"]
    return None


def is_on():
    return attempt("systemctl", "--user", "is-active", UNIT, ok=None).strip() == "active"


def switch(on):
    run("systemctl", "--user", "enable" if on else "disable", "--now", UNIT)


def set_gains(gains, id=None):
    """Save, and change the sound right away without a gap."""
    data = choices()
    data["gains"] = [round(max(-LIMIT, min(LIMIT, g)), 1) for g in gains]
    store(data)
    CONFIG.write_text(config(data["gains"]))
    if (id := id or node()) is not None:
        values = [f'"pre:Mult" {before(data["gains"])}'] + [f'"band{i}:Gain" {float(g)}' for i, g in enumerate(data["gains"])]
        out = run("pw-cli", "set-param", str(id), "Props", f"{{ params = [ {' '.join(values)} ] }}")
        if "rror" in out:
            raise ToolError("The equalizer did not take the change")
