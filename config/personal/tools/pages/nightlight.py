"""Night light: warmer colours in the evening, on a schedule or by hand."""

import re
import time

from common import ToolError, action, attempt, column, field, row, run
from hypr import FOLDER, write

FILE, UNIT = FOLDER / "hyprsunset.conf", "personal-blue-light.service"
NORMAL, WARM, COLD = 6500, 2000, 6500
LEVELS = {"A little warm": 5000, "Warm": 4000, "Very warm": 3000, "Candle": 2200}
HEAD = "# Made by the night light in Sound and screen tools. The first profile is the day, the second the night.\n"


def schedule():
    """(day starts, night starts, warmth, brightness), or nothing."""
    try:
        text = re.sub(r"#.*", "", FILE.read_text())
    except OSError:
        return None
    found = [dict(re.findall(r"([\w-]+)\s*=\s*(\S+)", block)) for block in re.findall(r"profile\s*\{(.*?)\}", text, re.S)]
    night = next((p for p in found if "time" in p and "temperature" in p), None)
    day = next((p for p in found if "time" in p and p.get("identity") == "true"), None)
    if not night or not day:
        return None
    return clock(day["time"]), clock(night["time"]), int(night["temperature"]), round(float(night.get("gamma", 1)) * 100)


def clock(text):
    found = re.fullmatch(r"([01]?\d|2[0-3])[:.]([0-5]\d)", (text or "").strip())
    if not found:
        raise ToolError("Give times as 21:30")
    return f"{int(found[1]):02}:{found[2]}"


def warmth():
    try:
        return int(attempt("hyprctl", "hyprsunset", "temperature").strip())
    except ValueError:
        return None


def is_off():
    return attempt("hyprctl", "hyprsunset", "identity", "get").strip() == "true"


def night_now(plan):
    now, (day, night) = time.strftime("%H:%M"), plan[:2]
    return night <= now or now < day if day < night else night <= now < day


def load(opts):
    plan, now = schedule(), warmth()
    off = now is None or is_off()
    shown = NORMAL if off else now
    rows = [row("now", {"name": "Now", "about": "Normal colours" if off else "Warm colours", "bar": "", "value": "Off" if off else f"{now} K"},
                {"bar": max(0, min(100, (COLD - shown) / (COLD - WARM) * 100))}, "" if off else "ok", [],
                ["warm"] + ([] if off else ["normal"]))]
    if plan:
        day, night, kelvin, gamma = plan
        rows.append(row("plan", {"name": "Every night", "about": f"From {night} until {day}" + (f", {gamma}% bright" if gamma < 100 else ""),
                                 "bar": "", "value": f"{kelvin} K"}, {"bar": (COLD - kelvin) / (COLD - WARM) * 100}, "ok", [], ["plan", "drop"],
                        {"from": night, "to": day, "level": next((k for k, v in LEVELS.items() if v == kelvin), ""), "dim": str(gamma)}))
    return {
        "columns": [column("name", "When", 140), column("about", "", 280), column("bar", "Normal to very warm", bar=True, slide="slide"),
                    column("value", "", 90, right=True)],
        "rows": rows, "filters": [], "refresh": 3000,
        "actions": {"warm": action("Choose warmth", form=[field("level", "Warmth", options=list(LEVELS), value="Warm")]),
                    "normal": action("Normal colours"), "drop": action("Remove schedule"),
                    "plan": action("Schedule", form=[
                        field("from", "From", "21:00", value="21:00"), field("to", "Until", "07:00", value="07:00"),
                        field("level", "Warmth", options=list(LEVELS), value="Warm"),
                        field("dim", "Brightness in %", "50 to 100", value="100")])},
        "toolbar": [] if plan else ["plan"],
        "summary": "The night light program is not running" if now is None else
        "What you set by hand lasts until the schedule changes it" if plan else "No schedule",
    }


def detail(id):
    return {"lines": [], "text": "Lower numbers are warmer: daylight is about 6500 K, a light bulb 2700 K."}


def apply(plan):
    if plan:
        day, night, kelvin, gamma = plan
        text = HEAD + f"profile {{\n    time = {day}\n    identity = true\n}}\n\n" \
            f"profile {{\n    time = {night}\n    temperature = {kelvin}\n    gamma = {gamma / 100:g}\n}}\n"
    else:
        text = HEAD
    write(FILE, text)
    run("systemctl", "--user", "restart", UNIT)


def act(name, id, form):
    if name == "drop":
        apply(None)
        return "No schedule"
    if name == "plan":
        day, night = clock(form.get("to")), clock(form.get("from"))
        if day == night:
            raise ToolError("The two times are the same")
        dim = (form.get("dim") or "100").strip().rstrip("%")
        if not dim.isdigit() or not 50 <= int(dim) <= 100:
            raise ToolError("Give the brightness from 50 to 100")
        old = schedule()
        kelvin = LEVELS.get(form.get("level")) or (old[2] if old else None)
        if not kelvin:
            raise ToolError("Choose how warm")
        apply((day, night, kelvin, int(dim)))
        return f"Every night from {night} until {day}"
    kelvin = round((COLD - float(form["slide"]) / 100 * (COLD - WARM)) / 100) * 100 if name == "slide" else \
        NORMAL if name == "normal" else LEVELS.get(form.get("level"))
    if not kelvin:
        raise ToolError("Choose how warm")
    if id == "plan":
        day, night, _, gamma = schedule()
        apply((day, night, min(kelvin, COLD - 100), gamma))
        return "Saved"
    if kelvin >= NORMAL:
        run("hyprctl", "hyprsunset", "identity")
        return "Normal colours"
    run("hyprctl", "hyprsunset", "temperature", str(kelvin))
    return f"{kelvin} K"
