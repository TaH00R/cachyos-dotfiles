"""Keyboard shortcuts: see, add, move, turn off, and find ones used twice."""

import re
from collections import defaultdict

from common import ToolError, action, column, field, one_line, row
from hypr import SCRIPTS, edit_state, load_state, normal, workspace_name, written
from pages.winrules import act as rules_act

CTL = "~/.config/personal/tools/deskctl.py"
# What a shortcut can do: name -> value to fill in -> action.
SIMPLE = {
    "Close window": ("window.close", []), "Float or tile window": ("window.float", [{"action": "toggle"}]),
    "Fullscreen": ("window.fullscreen", []), "Maximise": ("window.fullscreen", [{"mode": 1}]),
    "Keep window on top": ("window.pin", []), "Centre window": ("window.center", []),
}
COMMANDS = {
    "Choose a zone for window": f"{CTL} zones", "Screen ruler": f"{SCRIPTS}overlay ruler",
    "Find the pointer": f"{SCRIPTS}overlay locate", "Highlight the pointer": f"{SCRIPTS}overlay highlight",
    "Zoom in": f"{CTL} zoom in", "Zoom out": f"{CTL} zoom out", "Zoom off": f"{CTL} zoom off",
    "Record the screen": "~/.config/personal/tools/recorder.py toggle",
}
VALUED = ["Run a command", "Go to workspace", "Move window to workspace", "Open window profile"]
CHOICES = [*VALUED, *SIMPLE, *COMMANDS]


def form():
    return [field("keys", "Keys", "SUPER + SHIFT + K"), field("does", "What it does", options=CHOICES, value=VALUED[0]),
            field("value", "Command, workspace or profile", "kitty --title notes"), field("about", "Description", "Open notes")]


ACTIONS = {
    "add": action("Add shortcut", form=form()), "change": action("Change", form=form()),
    "remove": action("Remove", "Remove {name}?", True), "move": action("Change keys", form=[field("keys", "New keys", "SUPER + K")]),
    "off": action("Turn off", "Turn off {name}?"), "on": action("Turn on again"), "edit": action("Open in editor"),
}


def build(form):
    does, value = form.get("does"), (form.get("value") or "").strip()
    if does in SIMPLE:
        call, args = SIMPLE[does]
        result = {"call": call, "args": args}
    elif does in COMMANDS:
        result = {"command": COMMANDS[does]}
    elif does == "Run a command":
        result = {"command": one_line(value, "The command")}
    elif does in ("Go to workspace", "Move window to workspace"):
        if not (space := workspace_name(value)):
            raise ToolError("Give a workspace")
        hidden = space.startswith("special:") and does == "Go to workspace"
        result = {"call": "workspace.toggle_special", "args": [space.removeprefix("special:")]} if hidden else \
            {"call": "focus" if does == "Go to workspace" else "window.move", "args": [{"workspace": space}]}
    elif does == "Open window profile":
        if not re.fullmatch(r"[\w -]{1,40}", value):
            raise ToolError("Give the name of a profile")
        result = {"command": f"{CTL} profile '{value}'"}
    else:
        raise ToolError("Choose what it does")
    return {"keys": checked(form.get("keys")), "action": result, "does": does, "value": value,
            "about": " ".join((form.get("about") or "").split()) or does}


def checked(text):
    keys = normal((text or "").replace("Win", "SUPER"))
    if not keys:
        raise ToolError("Give the keys, such as SUPER + K")
    if "+" not in keys and len(keys) == 1:
        raise ToolError(f"That would take the {keys} key away from typing. Add SUPER, CTRL or ALT.")
    # Hyprland knows digits by position, which also works on other keyboard layouts.
    head, _, last = keys.rpartition(" + ")
    return f"{head} + code:{19 if last == '0' else int(last) + 9}" if last.isdigit() and len(last) == 1 else keys


def explain(act):
    if "command" in act:
        return act["command"]
    args = act.get("args") or []
    if act.get("call") == "exec_cmd":
        return str(args[0]).replace("/home/", "/home/", 1) if args else ""
    inner = ", ".join(" ".join(f"{k} {v}" for k, v in a.items()) if isinstance(a, dict) else str(a) for a in args)
    return "A function in your config" if act.get("call") == "function" else f"{act.get('call', '')} {inner}".strip()


def from_files():
    """Shortcut -> what your files bind to it, after their own unbinds."""
    found = {}
    for item in written()["binds"]:
        key = normal(item["keys"])
        if item.get("remove"):
            found.pop(key, None)
        else:
            found.setdefault(key, []).append(item)
    return found


def load(opts):
    state, rows, used = load_state(), [], defaultdict(int)
    off = {normal(keys) for keys in state["unbinds"]}
    files = from_files()
    for key, items in files.items():
        used[key] += 0 if key in off else len(items)
    for bind in state["binds"]:
        used[normal(bind["keys"])] += 1
    for index, bind in enumerate(state["binds"]):
        key = normal(bind["keys"])
        moved = "from" in bind
        rows.append(row(f"mine:{index}:{key}", {
            "name": key, "about": bind.get("about", ""), "does": explain(bind["action"]),
            "where": f"Moved from {bind['from']}" if moved else "Here"}, None, "warn" if used[key] > 1 else "ok",
            ["mine"] + (["twice"] if used[key] > 1 else []), (["remove"] if moved else ["change", "remove"]),
            {"keys": key, "does": bind.get("does", ""), "value": bind.get("value", ""), "about": bind.get("about", "")}))
    moved = {bind.get("from") for bind in state["binds"]}
    for key, items in files.items():
        for n, item in enumerate(items):
            twice = used[key] > 1 and key not in off
            fixed = any((i.get("action") or {}).get("call") == "function" for i in items)
            rows.append(row(
                f"file:{n}:{item['file']}:{item['line']}:{key}",
                {"name": key, "about": item["options"].get("description", ""), "does": explain(item["action"]),
                 "where": "Moved" if key in moved else "Turned off" if key in off else f"{item['file'].rsplit('/', 1)[-1]}:{item['line']}"},
                None, "muted" if key in off else "warn" if twice else "", ["files"] + (["twice"] if twice else []),
                ([] if key in moved else ["on"] if key in off else ([] if fixed else ["move"]) + ["off"]) + ["edit"],
                warn="Two shortcuts share these keys; both change." if len(items) > 1 else ""))
    return {
        "columns": [column("name", "Keys", 230), column("about", "Description", 200), column("does", "What it does"),
                    column("where", "Set in", 170)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["add"], "activate": ["change", "move"],
        "filters": [["", "All"], ["mine", "Made here"], ["twice", "Used twice"]], "order": ["name", False],
        "summary": f"Key combinations that do two things at once: {sum(c > 1 for c in used.values())}",
    }


def detail(id):
    kind, rest = id.split(":", 1)
    if kind == "mine":
        bind = load_state()["binds"][int(rest.split(":")[0])]
        return {"lines": [["Keys", normal(bind["keys"])]], "text": explain(bind["action"])}
    n, file, line, key = rest.split(":", 3)
    item = from_files()[key][int(n)]
    return {"lines": [["Written in", f"{file}, line {line}"],
                      *[[k.replace("_", " ").capitalize(), str(v)] for k, v in item["options"].items()]], "text": explain(item["action"])}


def act(name, id, form):
    if name == "edit":
        _, n, file, line, _ = id.split(":", 4)
        return rules_act("edit", f"file:{n}:{file}:{line}", {})
    if name == "add":
        bind = build(form)
        edit_state(lambda state: state["binds"].append(bind))
        return "Saved"
    if id.startswith("mine:"):
        _, index, key = id.split(":", 2)

        def change(state):
            index_ = int(index)
            if index_ >= len(state["binds"]) or normal(state["binds"][index_]["keys"]) != key:
                raise ToolError("The list changed. Refresh and try again.")
            if name == "change":
                state["binds"][index_] = build(form)
                return
            old = state["binds"].pop(index_).get("from")
            if old:  # Moving it back brings everything on those keys back.
                state["binds"] = [b for b in state["binds"] if b.get("from") != old]
                state["unbinds"] = [k for k in state["unbinds"] if normal(k) != old]
        edit_state(change)
        return "Saved" if name == "change" else "Removed"
    raw = id.split(":", 4)[4]
    items = from_files().get(raw)
    if not items:
        raise ToolError("That shortcut is gone. Refresh and try again.")
    names = list({item["keys"] for item in items})  # Unbinding needs the keys as they were written.

    def change(state):
        state["unbinds"] = [k for k in state["unbinds"] if normal(k) != raw]
        if name == "on":
            return
        state["unbinds"] += names
        if name == "move":
            keys = checked(form.get("keys"))
            if normal(keys) == raw:
                raise ToolError("Those are the same keys")
            state["binds"] += [{"keys": keys, "action": i["action"], "about": i["options"].get("description", ""),
                                "options": {k: v for k, v in i["options"].items() if k != "description"}, "from": raw}
                               for i in items]
    edit_state(change)
    return {"on": "Turned on", "off": "Turned off", "move": "Moved"}[name]
