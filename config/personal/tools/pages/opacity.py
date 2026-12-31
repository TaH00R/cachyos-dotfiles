"""How see-through windows are: for all, or per app."""

from common import action, column, field, row
from hypr import ctl, edit_state, load_state, set_rule, windows
from pages.winrules import percent

ALL = {"decoration:active_opacity": "The window you are using", "decoration:inactive_opacity": "Other windows",
       "decoration:fullscreen_opacity": "Fullscreen windows"}
ACTIONS = {"set": action("Change", form=[field("value", "Opacity in %", "10 to 100. 100 is solid")]),
           "solid": action("Make solid"), "remove": action("Undo my change")}


def load(opts):
    state = load_state()
    options = {o["name"]: o for o in ctl("descriptions") if o["name"] in ALL}
    rows = []
    for name, title in ALL.items():
        value = options[name]["current"] * 100
        mine = name in state["settings"]
        rows.append(row(name, {"name": title, "kind": "All programs", "bar": "", "value": f"{value:.0f}%"}, {"bar": value},
                        "ok" if mine else "", ["all"], ["set"] + (["remove"] if mine else []), {"value": f"{value:.0f}"}))
    rules = {r["app"]: r["opacity"] for r in state["rules"].values() if r.get("opacity") and not r["title"]}
    for app in sorted({w["class"] for w in windows()} | set(rules)):
        value = rules.get(app)
        rows.append(row("app:" + app, {"name": app, "kind": "Program", "bar": "", "value": f"{value * 100:.0f}%" if value else "As usual"},
                        {"bar": value * 100 if value else 0}, "ok" if value else "", ["app"],
                        ["set"] + (["remove"] if value else ["solid"]), {"value": f"{value * 100:.0f}" if value else ""}))
    return {
        "columns": [column("name", "Windows"), column("kind", "For", 130), column("bar", "", 200, bar=True),
                    column("value", "Opacity", 100, right=True)],
        "rows": rows, "actions": ACTIONS, "activate": ["set"], "filters": [["", "Everything"], ["app", "Programs"]],
        "summary": "Some programs have their own opacity in your config files; what you set here wins",
    }


def detail(id):
    return {"lines": [], "text": "" if id in ALL else "A value set here stays the same whether or not the window is in use."}


def act(name, id, form):
    value = None if name == "remove" else 1 if name == "solid" else percent(form.get("value"))
    if id in ALL:
        def change(state):
            state["settings"].pop(id, None)
            if value:
                state["settings"][id] = value
        edit_state(change)
    else:
        set_rule(id.removeprefix("app:"), opacity=value)
    return "Saved" if value else "Back to normal"
