"""Monitors: resolution, scale, rotation and arrangement."""

import re

from common import ToolError, action, column, field, row
from hypr import change_or_undo, ctl, edit_state, load_state

TURNS = {"None": 0, "90° right": 1, "Upside down": 2, "90° left": 3}
PLACES = {"Automatic": "auto", "Left of the others": "auto-left", "Right of the others": "auto-right",
          "Above the others": "auto-up", "Below the others": "auto-down"}
VRR = {"Default": None, "Off": 0, "On": 1, "Only fullscreen": 2}


def load(opts):
    mine, rows = load_state()["monitors"], []
    actions = {"off": action("Turn off", "Turn off {name}?"), "on": action("Turn on"), "reset": action("Undo my change")}
    screens = ctl("monitors", "all")
    active = [m for m in screens if not m["disabled"]]
    for m in screens:
        name, spec = m["name"], mine.get(m["name"], {})
        modes = sorted(set(m["availableModes"]), key=lambda s: [-float(n) for n in re.findall(r"[\d.]+", s)])
        others = [o["name"] for o in active if o["name"] != name]
        now = f"{m['width']}x{m['height']}@{m['refreshRate']:.2f}Hz"
        actions["set:" + name] = action("Change", form=[
            field("mode", "Resolution", options=["Best", *modes]), field("scale", "Scale", "1.25 makes everything 25% larger"),
            field("turn", "Rotation", options=list(TURNS))]
            + ([field("place", "Position", options=["As it is", *PLACES]), field("spot", "Or exact position", "1920,0"),
                field("mirror", "Show the same as", options=["Nothing", *others])] if others else [])
            + [field("vrr", "Variable refresh rate", options=list(VRR))])
        on = not m["disabled"]
        rows.append(row(
            name, {"name": name, "model": f"{m['make']} {m['model']}".strip(), "mode": now if on else "",
                   "scale": f"{m['scale']:.2f}" if on else "", "at": f"{m['x']}, {m['y']}" if on else "",
                   "state": "Off" if not on else "Mirror" if m["mirrorOf"] != "none" else "On"},
            None, "ok" if on else "muted", [], (["set:" + name] if on else ["on"]) + (["off"] if on and others else [])
            + (["reset"] if spec else []),
            {"mode": spec["mode"] + ("" if "Hz" in spec["mode"] else "Hz") if "@" in spec.get("mode", "") else "Best",
             "scale": f"{m['scale']:.2f}", "turn": next((k for k, v in TURNS.items() if v == m["transform"]), "None"),
             "place": "As it is", "spot": "", "mirror": spec.get("mirror", "Nothing"),
             "vrr": next(k for k, v in VRR.items() if v == spec.get("vrr"))}))
    return {
        "columns": [column("name", "Monitor", 130), column("model", "Model"), column("mode", "Resolution", 200),
                    column("scale", "Scale", 70), column("at", "Position", 110), column("state", "State", 80)],
        "rows": rows, "actions": actions, "activate": ["set:" + m["name"] for m in active], "filters": [],
        "summary": "Changes undo themselves unless you confirm within 15 seconds",
    }


def detail(id):
    m = next(m for m in ctl("monitors", "all") if m["name"] == id)
    size = (m.get("physicalWidth") or 0, m.get("physicalHeight") or 0)
    inches = (size[0] ** 2 + size[1] ** 2) ** 0.5 / 25.4
    lines = [["Size", f"{inches:.1f} inch"]] if inches else []
    if not m["disabled"]:
        lines += [["Room for windows", f"{m['width'] / m['scale']:.0f}x{m['height'] / m['scale']:.0f}"],
                  ["Workspace", m["activeWorkspace"]["name"]], ["Variable refresh rate", "Active" if m["vrr"] else "Not active"]]
    return {"lines": lines, "text": "\n".join(m["availableModes"])}


def build(form, monitor, old):
    mode, scale = form.get("mode") or "Best", (form.get("scale") or "").strip().replace(",", ".")
    if mode != "Best" and mode not in monitor["availableModes"]:
        raise ToolError("Choose a resolution from the list")
    if not re.fullmatch(r"\d(\.\d+)?", scale) or not 0.5 <= float(scale) <= 4:
        raise ToolError("Give a scale from 0.5 to 4")
    if form.get("turn") not in TURNS:
        raise ToolError("Choose a rotation")
    spec = {"mode": "preferred" if mode == "Best" else mode.removesuffix("Hz"), "scale": float(scale),
            "transform": TURNS[form["turn"]], "position": old.get("position", "auto")}
    if form.get("place") in PLACES:
        spec["position"] = PLACES[form["place"]]
    if spot := (form.get("spot") or "").strip():
        found = re.fullmatch(r"(-?\d{1,5})\s*[, x]\s*(-?\d{1,5})", spot)
        if not found:
            raise ToolError("Give the position as 1920,0")
        spec["position"] = f"{found[1]}x{found[2]}"
    if (mirror := form.get("mirror") or "Nothing") != "Nothing":
        spec["mirror"] = mirror
    if old.get("icc"):  # Set on the colour page of Sound and screen tools.
        spec["icc"] = old["icc"]
    if (vrr := VRR.get(form.get("vrr"))) is not None:
        spec["vrr"] = vrr
    return spec


def act(name, id, form):
    screens = ctl("monitors", "all")
    monitor = next((m for m in screens if m["name"] == id), None)
    if not monitor:
        raise ToolError("That monitor is gone")
    old = load_state()["monitors"].get(id, {})
    if name == "on":
        def change(state):
            state["monitors"][id].pop("disabled", None) if id in state["monitors"] else None
            if not state["monitors"].get(id):
                state["monitors"][id] = {"mode": "preferred", "position": "auto", "scale": "auto"}
        edit_state(change)
        return "Turned on"
    if name == "off":
        if sum(not m["disabled"] for m in screens) < 2:
            raise ToolError("This is the only screen")
        spec = {**old, "disabled": True}
    elif name == "reset":
        spec = None
    elif name == "set:" + id:
        spec = build(form, monitor, old)
    else:
        raise ToolError("Unknown action")

    def change(state):
        state["monitors"].pop(id, None)
        if spec:
            state["monitors"][id] = spec
    return change_or_undo(change, "Keep this screen setup?")
