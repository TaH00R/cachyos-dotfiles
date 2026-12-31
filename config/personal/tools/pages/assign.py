"""Which workspace each app opens on."""

import re

from common import action, column, field, row
from hypr import dispatch, load_state, set_rule, windows, workspace_name, written

ACTIONS = {
    "assign": action("Choose workspace", form=[
        field("space", "Workspace", "2, name:work, or special:notes for a hidden one"),
        field("quiet", "When it opens", options=["Go there", "Stay here"], value="Go there"),
        field("move", "Windows open now", options=["Leave them", "Move them too"], value="Leave them")]),
    "remove": action("Remove"),
}


def words(space):
    return space.removesuffix(" silent").replace("special:", "hidden: ").replace("name:", "")


def load(opts):
    rows, rules, seen = [], load_state()["rules"], set()
    now = {}
    for w in windows():
        now.setdefault(w["class"], []).append(w["workspace"]["name"])
    files = [(r["rule"]["match"]["class"], r["rule"]["workspace"], f"{r['file'].rsplit('/', 1)[-1]}:{r['line']}")
             for r in written()["rules"] if r["rule"].get("workspace") and "class" in (r["rule"].get("match") or {})]
    apps = list(dict.fromkeys([r["app"] for r in rules.values() if r.get("workspace") and not r["title"]] + sorted(now)))
    for app in apps:
        space = rules.get(f"{app}|", {}).get("workspace", "")
        own = next((f for f in files if re.fullmatch(f[0], app)), None)
        seen |= {own} if own else set()
        rows.append(row(
            app, {"name": app, "space": words(space or (own[1] if own else "")), "where": "Here" if space else own[2] if own else "",
                  "quiet": "Stay here" if (space or (own[1] if own else "")).endswith(" silent") else "Go there" if space or own else "",
                  "now": ", ".join(sorted({words(s) for s in now.get(app, [])}))},
            None, "ok" if space else "", ["set"] if space or own else [], ["assign"] + (["remove"] if space else []),
            {"space": space.removesuffix(" silent"), "quiet": "Stay here" if space.endswith(" silent") else "Go there"}))
    for item in files:
        if item not in seen:
            rows.append(row("file:" + item[0], {"name": re.sub(r"^\^\(?|\)?\$$", "", item[0]), "space": words(item[1]), "where": item[2],
                                                "quiet": "Stay here" if item[1].endswith(" silent") else "Go there", "now": ""},
                            None, "muted", ["set"]))
    return {
        "columns": [column("name", "Program"), column("space", "Opens on", 160), column("quiet", "When it opens", 130),
                    column("now", "Open now on", 160), column("where", "Set in", 170)],
        "rows": rows, "actions": ACTIONS, "activate": ["assign"], "filters": [["", "All"], ["set", "With a workspace"]],
        "summary": "Without one, apps open where you are",
    }


def detail(id):
    return {"lines": [], "text": "Set in your config files. Open the program to give it another workspace here."
            if id.startswith("file:") else ""}


def act(name, id, form):
    if name == "remove":
        set_rule(id, workspace=None)
        return "Removed"
    space = workspace_name(form.get("space"), form.get("quiet") == "Stay here")
    set_rule(id, workspace=space)
    if space and form.get("move") == "Move them too":
        for w in windows():
            if w["class"] == id:
                dispatch("window.move", workspace=space.removesuffix(" silent"), follow=False, window=f"address:{w['address']}")
    return "Saved" if space else "Removed"
