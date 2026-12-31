"""Brightness of every screen, and dimming beyond the lowest setting."""

import re
import threading

from common import ToolError, action, attempt, checkpoint, column, field, row, run

screens = {"found": None}
lock = threading.Lock()


def number(text, low, high):
    text = (text or "").strip().rstrip("%")
    if not text.isdigit() or not low <= int(text) <= high:
        raise ToolError(f"Give a number from {low} to {high}")
    return int(text)


def external(again=False):
    """Monitors on a cable that let the computer set their brightness: bus -> (name, value, highest)."""
    with lock:
        if screens["found"] is None or again:
            found = {}
            for block in re.split(r"\n(?=Display \d+)", attempt("ddcutil", "detect", "--brief", timeout=40)):
                bus = re.search(r"I2C bus:\s*/dev/i2c-(\d+)", block)
                if not block.lstrip().startswith("Display") or not bus:
                    continue
                name = re.search(r"Monitor:\s*(.+)", block)
                value = re.search(r"VCP 10 C (\d+) (\d+)", attempt("ddcutil", "--bus", bus[1], "getvcp", "10", "--brief", timeout=20))
                if value:
                    label = " ".join(name[1].replace(":", " ").split()) if name else "Monitor"
                    found[bus[1]] = [label, int(value[1]), int(value[2]) or 100]
            screens["found"] = found
        return screens["found"]


def plugged():
    from hypr import ctl
    return any(not m["name"].startswith(("eDP", "LVDS", "DSI")) for m in ctl("monitors"))


def panels():
    """Built-in screens: name -> percent."""
    out = attempt("brightnessctl", "-c", "backlight", "-l", "-m", ok=None)
    return {p[0]: round(int(p[2]) / int(p[4]) * 100) for p in (line.split(",") for line in out.splitlines()) if len(p) == 5}


def dimmed():
    try:
        return round(float(attempt("hyprctl", "hyprsunset", "gamma").strip()))
    except ValueError:
        return None


def load(opts):
    rows = []
    for name, value in panels().items():
        rows.append(row("panel:" + name, {"name": "Built-in screen", "about": "", "bar": "", "value": f"{value}%"},
                        {"bar": value}, "", [], ["set"], {"value": str(value)}))
    if plugged():
        for bus, (name, value, top) in external(opts.get("fresh")).items():
            share = round(value / top * 100)
            rows.append(row("cable:" + bus, {"name": name, "about": "Set in the monitor itself", "bar": "", "value": f"{share}%"},
                            {"bar": share}, "", [], ["set"], {"value": str(share)}))
    if (gamma := dimmed()) is not None:
        rows.append(row("dim:", {"name": "Extra dimming", "about": "Darker than the lowest setting", "bar": "",
                                 "value": f"{gamma}%"}, {"bar": max(0, (gamma - 20) / 0.8)}, "warn" if gamma < 100 else "", [],
                        ["set"] + (["normal"] if gamma < 100 else []), {"value": str(gamma)}))
    return {
        "columns": [column("name", "Screen", 220), column("about", "", 320), column("bar", "Brightness", bar=True, slide="slide"),
                    column("value", "", 70, right=True)],
        "rows": rows, "filters": [], "refresh": 2000,
        "actions": {"set": action("Set", form=[field("value", "Brightness in %", "50")]), "normal": action("Turn off")},
        "summary": "Extra dimming goes back to normal when you log out",
        "empty": "No screen lets the computer set its brightness",
    }


def detail(id):
    return {"lines": [], "text": {"panel": "The brightness keys change this too.",
                                  "cable": "Some monitors react slowly. If nothing happens, turn on DDC/CI in the monitor's own menu.",
                                  "dim": "This makes the picture darker, not the lamp behind it, so it saves no power."}[id.split(":")[0]]}


def act(name, id, form):
    kind, _, device = id.partition(":")
    slide = float(form["slide"]) if form.get("slide") else None
    if kind == "panel" and device in panels():
        value = max(1, round(slide)) if slide is not None else number(form.get("value"), 1, 100)
        run("brightnessctl", "-q", "-c", "backlight", "-d", device, "set", f"{value}%")
    elif kind == "cable" and device in external():
        value = round(slide) if slide is not None else number(form.get("value"), 0, 100)
        screen = external()[device]
        run("ddcutil", "--bus", device, "--noverify", "setvcp", "10", str(round(value / 100 * screen[2])), timeout=20)
        screen[1] = round(value / 100 * screen[2])
    elif kind == "dim":
        value = 100 if name == "normal" else round(20 + slide * 0.8) if slide is not None else number(form.get("value"), 20, 100)
        run("hyprctl", "hyprsunset", "gamma", str(value))
    else:
        raise ToolError("That screen is gone")
    return f"{value}%"
