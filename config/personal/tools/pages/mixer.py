"""Volume of every program that plays or records sound."""

from common import ToolError, action, column, field, row, run
from sound import TOP, defaults, inputs, label, labels, level, outputs, pactl, percent, program

PARTS = {"play": ("sink-input", "sink-inputs"), "record": ("source-output", "source-outputs"),
         "output": ("sink", "sinks"), "input": ("source", "sources")}


def load(opts):
    sinks, sources = outputs(), inputs()
    main_out, main_in = defaults()
    rows = []

    def add(kind, id, name, about, item, device, extra=(), tone=""):
        volume = level(item)
        rows.append(row(
            f"{kind}:{id}", {"name": name, "about": about, "device": device, "bar": "",
                             "value": "Muted" if item["mute"] else f"{volume}%"},
            {"bar": volume / TOP * 100, "name": len(rows)}, "warn" if item["mute"] or volume > 100 else tone, [],
            ["unmute" if item["mute"] else "mute", "set", *extra], {"value": str(volume)}))

    for sink in sinks:
        if sink["name"] == main_out:
            add("output", sink["index"], "Everything you hear", "Main volume", sink, label(sink))
    for source in sources:
        if source["name"] == main_in:
            add("input", source["index"], "Your microphone", "Main microphone", source, label(source))
    for kind, devices, title in (("play", sinks, "Playing"), ("record", pactl("sources"), "Recording")):
        where = {d["index"]: label(d) for d in devices}
        for stream in pactl(PARTS[kind][1]):
            props = stream["properties"]
            # The equalizer's own connection to the speakers is not a program.
            if props.get("node.name", "").startswith("personal.") or not stream.get("volume"):
                continue
            about = props.get("media.name") or title
            add(kind, stream["index"], program(stream), about if kind == "play" else f"Recording: {about}", stream,
                where.get(stream.get("sink" if kind == "play" else "source"), ""), ["move" if kind == "play" else "listen"])
    return {
        "columns": [column("name", "Program", 210), column("about", "What"), column("device", "On", 170),
                    column("bar", "Volume", 230, bar=True, slide="slide"), column("value", "", 70, right=True)],
        "rows": rows, "refresh": 1500, "filters": [], "order": ["name", False],
        "actions": {"mute": action("Mute"), "unmute": action("Unmute"),
                    "set": action("Set volume", form=[field("value", "Volume in %", f"0 to {TOP}")]),
                    "move": action("Play on", form=[field("device", "Device", options=list(labels(sinks)))]),
                    "listen": action("Record from", form=[field("device", "Microphone", options=list(labels(sources)))])},
        "activate": ["mute", "unmute"], "summary": "Drag to change. Above 100% may distort. Programs keep their own volume",
        "empty": "No program is using sound",
    }


def find(id):
    kind, _, index = id.partition(":")
    item = next((i for i in pactl(PARTS[kind][1]) if str(i["index"]) == index), None) if kind in PARTS else None
    if not item:
        raise ToolError("That program stopped using sound")
    return kind, index, item


def detail(id):
    kind, _, item = find(id)
    props = item["properties"]
    wanted = (("Program", "application.process.binary"), ("Process", "application.process.id"), ("Playing", "media.name"),
              ("Kind", "media.role"), ("Device", "device.description"))
    return {"lines": [[name, props[key]] for name, key in wanted if props.get(key)]
            + [["Format", item.get("sample_specification", "")]]}


def act(name, id, form):
    kind, index, item = find(id)
    word = PARTS[kind][0]
    if name in ("mute", "unmute"):
        run("pactl", f"set-{word}-mute", index, "1" if name == "mute" else "0")
        return "Muted" if name == "mute" else "Unmuted"
    if name in ("slide", "set"):
        volume = percent(form)
        run("pactl", f"set-{word}-volume", index, f"{volume}%")
        if volume and item["mute"]:
            run("pactl", f"set-{word}-mute", index, "0")
        return f"{volume}%"
    device = labels(outputs() if name == "move" else inputs()).get(form.get("device"))
    if not device or kind not in ("play", "record"):
        raise ToolError("Choose a device from the list")
    run("pactl", f"move-{word}", index, device["name"])
    return f"Moved to {form['device']}"
