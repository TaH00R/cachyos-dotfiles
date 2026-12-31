"""Display colours: test pictures, a correction by eye, or a measured profile."""

import json
import re

from common import HOME, STATE, ToolError, action, column, field, launch, place, row
from hypr import change_or_undo, ctl, edit_state, load_state
from icc import profile

FOLDER = STATE / "colour"
PARTS = [("gamma", "Middle tones", 0.6, 1.6), ("red", "Red middle tones", 0.6, 1.6), ("green", "Green middle tones", 0.6, 1.6),
         ("blue", "Blue middle tones", 0.6, 1.6), ("rtop", "Red strength", 0.5, 1.0), ("gtop", "Green strength", 0.5, 1.0),
         ("btop", "Blue strength", 0.5, 1.0)]
HELP = {"gamma": "In the gamma picture, the bar marked 2.2 should melt into its stripes. Raise this if a higher number does.",
        "rtop": "Lower the strongest colour until white looks white, without a tint."}


def chosen(name):
    try:
        return {p[0]: 1.0 for p in PARTS} | json.loads((FOLDER / f"{name}.json").read_text())
    except (OSError, ValueError):
        return {p[0]: 1.0 for p in PARTS}


def screens():
    return [m["name"] for m in ctl("monitors")]


def load(opts):
    names = screens()
    name = opts.get("screen") if opts.get("screen") in names else names[0]
    values, used = chosen(name), load_state()["monitors"].get(name, {}).get("icc", "")
    own = used == str(FOLDER / f"{name}.icc")
    rows = [row(f"{name}:{key}", {"name": title, "bar": "", "value": f"{values[key]:.2f}"},
                {"bar": (values[key] - low) / (high - low) * 100, "name": n}, "ok" if values[key] != 1 else "", [], ["zero"])
            for n, (key, title, low, high) in enumerate(PARTS)]
    return {
        "columns": [column("name", "Correction", 220), column("bar", "Less, more", bar=True, slide="slide"), column("value", "", 80, right=True)],
        "rows": rows, "order": ["name", False], "filters": [], "activate": ["zero"],
        "selects": [{"id": "screen", "options": names, "value": name}] if len(names) > 1 else [],
        "actions": {"pictures": action("Test pictures"), "apply": action("Apply"), "zero": action("Reset"),
                    "file": action("Use profile file", form=[field("file", "Colour profile (.icc or .icm)", "~/Downloads/screen.icc")]),
                    "off": action("Turn off")},
        "toolbar": ["pictures", "apply", "file"] + (["off"] if used else []),
        "summary": "Your correction is in use" if own else f"Using {used.rsplit('/', 1)[-1]}" if used else
        "No correction in use. Set the sliders, then Apply",
    }


def detail(id):
    key = id.split(":")[-1]
    return {"lines": [], "text": HELP.get("rtop" if key.endswith("top") else "gamma" if key == "gamma" else "",
                                          "Raise it if dark and middle greys lack this colour, lower it if they have too much.")
            + "\n\nFor exact colours you need a measuring device; load the profile it makes with Use profile file."}


def use(name, path):
    """Hyprland takes the profile with the rest of the screen's settings, so those are kept as they are."""
    m = next((m for m in ctl("monitors") if m["name"] == name), None)
    if not m:
        raise ToolError("That screen is gone")
    before = load_state()["monitors"].get(name)

    def change(state):
        spec = dict(state["monitors"].get(name) or {
            "mode": f"{m['width']}x{m['height']}@{m['refreshRate']:.2f}", "position": "auto", "scale": round(m["scale"], 2),
            "transform": m["transform"], "colour_only": True})
        spec.pop("icc", None)
        if path:
            spec["icc"] = str(path)
        if path or not spec.get("colour_only"):
            state["monitors"][name] = spec
        else:
            state["monitors"].pop(name, None)
    if not path:
        edit_state(change)
        return "Turned off"
    if before and before.get("icc") == str(path):  # The same file with new contents: let go of it first.
        edit_state(lambda state: state["monitors"][name].pop("icc"))
    return change_or_undo(change, "Keep these colours?")


def current(id):
    from common import options
    names = screens()
    return id.rsplit(":", 1)[0] if ":" in id else options().get("screen") if options().get("screen") in names else names[0]


def act(name, id, form):
    screen = current(id)
    if screen not in screens():
        raise ToolError("That screen is gone")
    if name == "pictures":
        launch(str(HOME / ".config/personal/scripts/overlay"), "pictures", json.dumps({"screen": screen}))
        return "Click or press space for the next picture, Esc to stop"
    if name in ("slide", "zero"):
        key = id.rsplit(":", 1)[1]
        low, high = next((p[2], p[3]) for p in PARTS if p[0] == key)
        values = chosen(screen)
        values[key] = 1.0 if name == "zero" else round(low + float(form["slide"]) / 100 * (high - low), 2)
        FOLDER.mkdir(parents=True, exist_ok=True)
        (FOLDER / f"{screen}.json").write_text(json.dumps(values))
        return "Press Apply to see it"
    if name == "apply":
        v = chosen(screen)
        FOLDER.mkdir(parents=True, exist_ok=True)
        path = FOLDER / f"{screen}.icc"
        path.write_bytes(profile([v["gamma"] * v[c] for c in ("red", "green", "blue")], [v["rtop"], v["gtop"], v["btop"]]))
        return use(screen, path)
    if name == "file":
        path = place(form.get("file"))
        data = path.read_bytes()[:128] if path.is_file() else b""
        if data[36:40] != b"acsp" or data[12:16] != b"mntr" or not re.fullmatch(r"[^\n]+", str(path)):
            raise ToolError("That is not a colour profile for a screen")
        return use(screen, path)
    if name == "off":
        return use(screen, None)
    raise ToolError("Unknown action")
