"""Window rules: how each app's windows open."""

import json
import re
import shutil

from common import HOME, ToolError, action, column, edit, field, launch, row
from hypr import FOLDER, OPENS, edit_state, load_state, rule_effects, window, windows, workspace_name, written


def form():
    return [field("app", "Program", "kitty, or steam_app_* for several"),
            field("title", "Only when the title is", "Empty for every window, * for anything"),
            field("open", "Open it", options=["As usual", *OPENS], value="As usual"),
            field("size", "Size when floating", "1200x700"),
            field("position", "Position when floating", "centre, or 100,50"),
            field("workspace", "On workspace", "2, name:work or special:notes"),
            field("quiet", "When it opens there", options=["Go there", "Stay here"], value="Go there"),
            field("pin", "Always on top", options=["No", "Yes"], value="No"),
            field("opacity", "Opacity in %", "10 to 100")]


ACTIONS = {
    "add": action("Add rule", form=form()), "rule": action("Make rule", form=form()), "change": action("Change", form=form()),
    "remove": action("Remove", "Remove the rule for {name}?", True), "edit": action("Open in editor"),
}
WORDS = {"float": "floating", "tile": "tiled", "maximize": "maximised", "center": "centred", "pin": "on top"}


def words(effects):
    parts = []
    for key, value in effects.items():
        if value is True:
            parts.append(WORDS.get(key, key.replace("_", " ")))
        else:
            text = "x".join(map(str, value)) if isinstance(value, list) else value
            parts.append(f"{key.replace('_', ' ')} {text if not isinstance(text, bool) else 'off'}")
    return ", ".join(parts)


def percent(text):
    text = str(text or "").strip().rstrip("%")
    if not text:
        return None
    if not text.isdigit() or not 10 <= int(text) <= 100:
        raise ToolError("Give the opacity as 10 to 100")
    return int(text) / 100


def filled(rule):
    size, position, space = rule.get("size"), rule.get("position"), rule.get("workspace", "")
    return {"app": rule.get("app", ""), "title": rule.get("title", ""), "open": rule.get("open", "As usual"),
            "size": "x".join(map(str, size)) if size else "",
            "position": position if isinstance(position, str) else ",".join(map(str, position or [])),
            "workspace": space.removesuffix(" silent"), "quiet": "Stay here" if space.endswith(" silent") else "Go there",
            "pin": "Yes" if rule.get("pin") else "No",
            "opacity": f"{rule['opacity'] * 100:.0f}" if rule.get("opacity") else ""}


def load(opts):
    mine, rows = load_state()["rules"], []
    for id, rule in mine.items():
        rows.append(row("mine:" + id, {"name": rule["app"] or "Any program", "title": rule["title"], "does": words(rule_effects(rule)),
                                       "where": "Here"}, None, "ok", ["mine"], ["change", "remove"], filled(rule)))
    for index, item in enumerate(written()["rules"]):
        rule = dict(item["rule"])
        match = rule.pop("match", None) or {}
        name = match.pop("class", "") or rule.pop("name", "")
        rows.append(row(f"file:{index}:{item['file']}:{item['line']}", {
            "name": re.sub(r"^\^\(?|\)?\$$", "", name) or "Any program",
            "title": ", ".join(f"{v}" if k == "title" else f"{k} {v}" for k, v in match.items()),
            "does": words(rule), "where": f"{item['file'].rsplit('/', 1)[-1]}:{item['line']}"},
            None, "muted", ["files"], ["edit"]))
    for name in sorted({w["class"] for w in windows()}):
        rows.append(row("open:" + name, {"name": name, "title": "", "does": "", "where": "Open now"}, None, "", ["open"],
                        ["rule"], filled({"app": name})))
    return {
        "columns": [column("name", "Program", 230), column("title", "Only when", 200), column("does", "What happens"),
                    column("where", "Set in", 150)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["add"], "activate": ["change", "rule"],
        "filters": [["mine", "Made here"], ["open", "Open programs"], ["files", "In your config files"], ["", "All"]],
        "summary": "Rules apply to windows opened from now on", "empty": "No rules yet. Pick a program under Open programs.",
    }


def detail(id):
    kind, rest = id.split(":", 1)
    if kind == "open":
        found = [w for w in windows() if w["class"] == rest]
        return {"lines": [["Class", rest], ["Windows", str(len(found))]], "text": "\n".join(w["title"] for w in found)}
    if kind == "mine":
        return {"lines": [[k.capitalize(), v] for k, v in filled(load_state()["rules"][rest]).items() if v]}
    item = written()["rules"][int(rest.split(":")[0])]
    return {"lines": [["Written in", f"{item['file']}, line {item['line']}"]],
            "text": json.dumps(item["rule"], indent=2, ensure_ascii=False)}


def build(form):
    app, title = (" ".join((form.get(k) or "").split()) for k in ("app", "title"))
    if not app and not title:
        raise ToolError("Give a program or a title")
    size = re.fullmatch(r"(\d{2,5})\s*[x×, ]\s*(\d{2,5})", (form.get("size") or "").strip())
    if form.get("size", "").strip() and not size:
        raise ToolError("Give the size as 1200x700")
    where = (form.get("position") or "").strip().lower()
    spot = re.fullmatch(r"(-?\d{1,5})\s*[, ]\s*(-?\d{1,5})", where)
    if where and not spot and where not in ("centre", "center"):
        raise ToolError("Give the position as centre, or as 100,50")
    rule = {"app": app, "title": title, "open": form.get("open") if form.get("open") in OPENS else None,
            "size": [int(size[1]), int(size[2])] if size else None,
            "position": [int(spot[1]), int(spot[2])] if spot else "centre" if where else None,
            "workspace": workspace_name(form.get("workspace"), form.get("quiet") == "Stay here"),
            "pin": form.get("pin") == "Yes", "opacity": percent(form.get("opacity"))}
    if (size or where) and rule["open"] != "Floating" and not rule["pin"]:
        raise ToolError("Size and position need Floating")
    rule = {k: v for k, v in rule.items() if v or k in ("app", "title")}
    if len(rule) == 2:
        raise ToolError("Choose at least one thing the rule should do")
    return rule


def act(name, id, form):
    kind, _, rest = id.partition(":")
    if name == "edit":
        _, file, line = rest.split(":")
        path = FOLDER / file
        if shutil.which("code"):
            launch("code", "--goto", f"{path}:{line}")
        else:
            edit(path)
        return "Opened"
    if name == "remove":
        edit_state(lambda state: state["rules"].pop(rest, None))
        return "Removed"
    rule = build(form)
    key = f"{rule['app']}|{rule['title']}"

    def change(state):
        if name == "change":
            state["rules"].pop(rest, None)
        elif key in state["rules"]:
            raise ToolError("There is a rule for that already: change it instead")
        state["rules"][key] = rule
    edit_state(change)
    return "Saved. It applies to windows opened from now on."
