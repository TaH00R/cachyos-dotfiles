"""Window layouts: divide the screen into zones and put windows in them."""

import re

from common import ToolError, action, column, field, row
from hypr import edit_state, load_state, normal
from pages.shortcuts import COMMANDS, checked, from_files
from zones import BUILT_IN, arrange, current, designer, layouts

COMMAND = COMMANDS["Choose a zone for window"]
ACTIONS = {
    "new": action("Design new layout", form=[field("name", "Name", "Coding")]), "use": action("Use this one"),
    "design": action("Change zones"), "copy": action("Copy and change", form=[field("name", "Name of the copy", "My thirds")]),
    "delete": action("Delete", "Delete the layout {name}?", True), "arrange": action("Arrange this workspace"),
    "key": action("Set shortcut", form=[field("keys", "Keys to choose a zone", "SUPER + H")]),
}


def load(opts):
    state = load_state()
    used = current(state)
    keys = [normal(b["keys"]) for b in state["binds"] if b["action"].get("command") == COMMAND]
    rows = []
    for name, zones in layouts(state).items():
        built = name not in state["zones"]["layouts"]
        rows.append(row(name, {"name": name, "count": str(len(zones)), "kind": "Built in" if built else "Yours",
                               "state": "In use" if name == used else ""}, {"count": len(zones)}, "ok" if name == used else "", [],
                        ([] if name == used else ["use"]) + (["copy"] if built else ["design", "copy", "delete"])))
    return {
        "columns": [column("name", "Layout"), column("count", "Zones", 80, right=True), column("kind", "", 110), column("state", "State", 110)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["arrange", "key", "new"], "activate": ["use"], "filters": [],
        "summary": f"{keys[0]} puts the window you are using in a zone" if keys else "Set a shortcut to put windows in zones",
    }


def detail(id):
    zones = layouts()[id]
    # A small drawing, 32 by 12 characters.
    grid = [[" "] * 33 for _ in range(13)]
    for number, (x, y, w, h) in enumerate(zones, 1):
        x1, y1, x2, y2 = round(x * 32), round(y * 12), round((x + w) * 32), round((y + h) * 12)
        for c in range(x1, x2 + 1):
            for r in (y1, y2):
                grid[r][c] = "+" if grid[r][c] in "|+" or c in (x1, x2) else "-"
        for r in range(y1, y2 + 1):
            for c in (x1, x2):
                grid[r][c] = "+" if grid[r][c] in "-+" or r in (y1, y2) else "|"
        grid[(y1 + y2) // 2][(x1 + x2) // 2] = str(number % 10)
    return {"lines": [["Zones", str(len(zones))]], "text": "\n".join("".join(line).rstrip() for line in grid)}


def named(text):
    name = " ".join((text or "").split())
    if not re.fullmatch(r"[\w -]{1,40}", name):
        raise ToolError("Give a name of letters, digits and spaces")
    if name in layouts():
        raise ToolError("There is a layout with that name already")
    return name


def act(name, id, form):
    if name == "arrange":
        return f"Placed {arrange()} windows"
    if name == "new":
        designer(named(form.get("name")))
        return "Draw the zones on the screen, then press Enter"
    if name == "design" and id not in BUILT_IN:
        designer(id)
        return "Change the zones, then press Enter"

    def change(state):
        own = state["zones"]
        if name == "use" and id in layouts(state):
            own["current"] = id
        elif name == "copy":
            own["layouts"][copy] = layouts(state)[id]
        elif name == "delete" and id in own["layouts"]:
            del own["layouts"][id]
        elif name == "key":
            state["binds"] = [b for b in state["binds"] if b["action"].get("command") != COMMAND]
            state["binds"].append({"keys": keys, "action": {"command": COMMAND}, "does": "Choose a zone for window", "value": "",
                                   "about": "Choose a zone"})
        else:
            raise ToolError("That layout is gone")
    copy = named(form.get("name")) if name == "copy" else ""
    if name == "key":
        keys = checked(form.get("keys"))
        if normal(keys) in from_files() and normal(keys) not in map(normal, load_state()["unbinds"]):
            raise ToolError("Those keys are in use already. See Shortcuts.")
    edit_state(change, apply=name == "key")
    if name == "copy":
        designer(copy)
        return "Change the zones, then press Enter"
    return {"use": "In use", "delete": "Deleted", "key": "Saved"}[name]
