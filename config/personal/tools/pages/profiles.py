"""Save which programs are open where, and bring it all back later."""

import re

from common import ToolError, action, column, field, row, slug, when
from profiles import FOLDER, capture, restore, saved, store

ACTIONS = {
    "save": action("Save open windows", form=[field("name", "Name", "Coding")]), "restore": action("Restore"),
    "update": action("Save again", "Replace {name} with the windows open now?"),
    "delete": action("Delete", "Delete the profile {name}?", True),
}


def load(opts):
    return {
        "columns": [column("name", "Profile", 220), column("apps", "Programs"), column("count", "Windows", 80, right=True),
                    column("at", "Saved", 130)],
        "rows": [row(name, {"name": name, "apps": ", ".join(dict.fromkeys(w["app"] for w in p["windows"])),
                            "count": str(len(p["windows"])), "at": when(p["at"])}, {"at": p["at"], "count": len(p["windows"])},
                     "", [], ["restore", "update", "delete"]) for name, p in saved().items()],
        "actions": ACTIONS, "toolbar": ["save"], "activate": ["restore"], "filters": [],
        "summary": "Restoring moves open windows and starts missing programs. It closes nothing",
        "empty": "Open your programs where you want them, then save them here",
    }


def detail(id):
    lines = [[w["app"], ("Hidden: " + w["workspace"][8:] if w["workspace"].startswith("special:") else f"Workspace {w['workspace']}")
              + (", floating" if w["floating"] else "") + ("" if w["command"] else ", can't be started again")]
             for w in saved()[id]["windows"]]
    return {"lines": lines, "text": f"Shortcut: choose Open window profile, with the name {id}"}


def act(name, id, form):
    if name == "save":
        title = " ".join((form.get("name") or "").split())
        if not re.fullmatch(r"[\w -]{1,40}", title):
            raise ToolError("Give a name of letters, digits and spaces")
        if (FOLDER / f"{slug(title)}.json").exists():
            raise ToolError("There is a profile with that name already")
        return f"Saved {capture(title)} windows"
    if id not in saved():
        raise ToolError("That profile is gone")
    if name == "restore":
        return restore(id)
    if name == "update":
        return f"Saved {capture(id)} windows"
    (FOLDER / f"{slug(id)}.json").unlink()
    return "Deleted"
