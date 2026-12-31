"""Keep windows on top, now or every time they open."""

from common import action, column, row
from hypr import dispatch, load_state, set_rule, window, windows

ACTIONS = {
    "pin": action("Keep on top"), "unpin": action("Stop keeping on top"),
    "always": action("Every time it opens"), "never": action("Not every time"), "focus": action("Go to window"),
}


def load(opts):
    rules, rows = load_state()["rules"], []
    for w in windows():
        always = bool(rules.get(f"{w['class']}|", {}).get("pin"))
        rows.append(row(
            w["address"], {"name": w["class"], "title": w["title"], "space": w["workspace"]["name"].replace("special:", "hidden: "),
                           "now": "On top" if w["pinned"] else "Floating" if w["floating"] else "", "always": "Yes" if always else ""},
            None, "ok" if w["pinned"] else "", ["pinned"] if w["pinned"] else [],
            ["unpin" if w["pinned"] else "pin", "never" if always else "always", "focus"]))
    open_ = {w["class"] for w in windows()}
    for key, rule in rules.items():
        if rule.get("pin") and not rule["title"] and rule["app"] not in open_:
            rows.append(row("rule:" + rule["app"], {"name": rule["app"], "title": "", "space": "", "now": "Not open", "always": "Yes"},
                            None, "muted", [], ["never"]))
    return {
        "columns": [column("name", "Program", 220), column("title", "Window"), column("space", "Workspace", 130),
                    column("now", "Now", 100), column("always", "Every time", 100)],
        "rows": rows, "actions": ACTIONS, "refresh": 3000, "activate": ["pin", "unpin"],
        "filters": [["", "All"], ["pinned", "On top"]],
        "summary": "A window on top floats above the others and follows you to every workspace", "empty": "No windows are open",
    }


def detail(id):
    if id.startswith("rule:"):
        return {"lines": []}
    w = window(id)
    return {"lines": [["Title", w["title"]], ["Size", f"{w['size'][0]}x{w['size'][1]}"], ["Position", f"{w['at'][0]}, {w['at'][1]}"]]}


def act(name, id, form):
    app = id[5:] if id.startswith("rule:") else window(id)["class"]
    target = f"address:{id}"
    if name == "pin":
        # Only floating windows can be on top.
        dispatch("window.float", action="on", window=target)
        dispatch("window.pin", action="on", window=target)
        return "It stays on top"
    if name == "unpin":
        dispatch("window.pin", action="off", window=target)
        return "It is a normal floating window now"
    if name == "focus":
        dispatch("focus", window=target)
        return "Done"
    set_rule(app, pin=name == "always")
    return "Saved for the next time it opens"
