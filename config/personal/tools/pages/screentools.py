"""Ruler, pointer finder, pointer highlighter and magnifier."""

import subprocess

from common import HOME, ToolError, action, column, field, launch, row
from hypr import ctl, edit_state, evaluate, load_state, normal
from pages.shortcuts import CTL, COMMANDS, checked, explain, from_files

OVERLAY = str(HOME / ".config/personal/scripts/overlay")
TOOLS = {
    "Screen ruler": "Drag to measure anything on screen. Esc closes it",
    "Find the pointer": "Rings close in on the pointer",
    "Highlight the pointer": "A ring follows the pointer and clicks show ripples. Start it again to stop",
    "Zoom in": "Magnifies the screen around the pointer", "Zoom out": "", "Zoom off": "",
}
ACTIONS = {"start": action("Start"), "key": action("Set shortcut", form=[field("keys", "Keys", "SUPER + F2")]),
           "drop": action("Remove shortcut"),
           "zoom": action("Set zoom", form=[field("value", "Zoom, 1 to 10", "2", value="2")])}


def keys_for(command, state):
    found = [normal(b["keys"]) for b in state["binds"] if b["action"].get("command") == command]
    if not found and command.startswith(f"{CTL} zoom") and not command.endswith("off"):
        wanted = ("SUPER + Plus", "SUPER + code:86") if command.endswith("in") else ("SUPER + Minus", "SUPER + code:82")
        found = [k for k in from_files() if k in wanted and "code" not in k]
    return found


def load(opts):
    state = load_state()
    zoom = next(o["current"] for o in ctl("descriptions") if o["name"] == "cursor:zoom_factor")
    rows = []
    for name, about in TOOLS.items():
        mine = any(b["action"].get("command") == COMMANDS[name] for b in state["binds"])
        rows.append(row(name, {"name": name, "keys": ", ".join(keys_for(COMMANDS[name], state)), "about": about}, None, "", [],
                        ["start", "key"] + (["drop"] if mine else [])))
    return {
        "columns": [column("name", "Tool", 230), column("keys", "Shortcut", 200), column("about", "What it does")],
        "rows": rows, "actions": ACTIONS, "toolbar": ["zoom"], "activate": ["start"], "filters": [],
        "summary": f"Zoom is {zoom:g}×" if zoom != 1 else "Give the ones you like a shortcut",
    }


def detail(id):
    return {"lines": [], "text": TOOLS[id]}


def set_zoom(change):
    now = next(o["current"] for o in ctl("descriptions") if o["name"] == "cursor:zoom_factor")
    value = 1 if change == "off" else now * 1.25 if change == "in" else now / 1.25 if change == "out" else float(change)
    value = round(max(1, min(10, value)), 3)
    evaluate(f"hl.config({{ cursor = {{ zoom_factor = {value} }} }})")
    return value


def act(name, id, form):
    if name == "zoom":
        try:
            return f"Zoom is {set_zoom((form.get('value') or '').replace(',', '.')):g}×"
        except ValueError:
            raise ToolError("Give a number from 1 to 10") from None
    command = COMMANDS[id]
    if name == "start":
        if id.startswith("Zoom"):
            return f"Zoom is {set_zoom(id.split()[1]):g}×"
        launch(OVERLAY, command.split()[-1])
        return "Started"

    def change(state):
        state["binds"] = [b for b in state["binds"] if b["action"].get("command") != command]
        if name == "key":
            state["binds"].append({"keys": checked(form.get("keys")), "action": {"command": command}, "does": id, "value": "",
                                   "about": id, **({"options": {"repeating": True}} if id in ("Zoom in", "Zoom out") else {})})
    taken = name == "key" and normal(form.get("keys") or "") in from_files() \
        and normal(form["keys"]) not in map(normal, load_state()["unbinds"])
    if taken:
        raise ToolError("Those keys are in use already. See Shortcuts.")
    edit_state(change)
    return "Saved"
