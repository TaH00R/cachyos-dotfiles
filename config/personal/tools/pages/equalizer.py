"""Shape the sound of everything you hear."""

import re

from common import ToolError, action, column, field, row
from equalizer import BANDS, CONFIG, LIMIT, PRESETS, choices, config, is_on, set_gains, store, switch

WORDS = {31: "Rumble", 62: "Deep bass", 125: "Bass", 250: "Warmth", 500: "Body", 1000: "Middle", 2000: "Presence",
         4000: "Clarity", 8000: "Brightness", 16000: "Air"}


def load(opts):
    data, on = choices(), is_on()
    sets = {**PRESETS, **data["own"]}
    name = next((k for k, v in sets.items() if [float(g) for g in v] == [float(g) for g in data["gains"]]), "Your own")
    rows = [row(str(i), {"name": f"{f} Hz" if f < 1000 else f"{f // 1000} kHz", "about": WORDS[f], "bar": "", "value": f"{gain:+.1f} dB"},
                {"name": f, "bar": (gain + LIMIT) / LIMIT / 2 * 100}, "" if on else "muted", [], ["set", "zero"], {"value": f"{gain:g}"})
            for i, (f, gain) in enumerate(zip(BANDS, data["gains"]))]
    return {
        "columns": [column("name", "Pitch", 100), column("about", "", 130), column("bar", "Quieter, louder", bar=True, slide="slide"),
                    column("value", "Change", 100, right=True)],
        "rows": rows, "order": ["name", False], "filters": [], "activate": ["zero"],
        "actions": {"on": action("Turn on"), "off": action("Turn off"), "zero": action("Reset"),
                    "set": action("Set", form=[field("value", "Change in dB", f"-{LIMIT} to {LIMIT}")]),
                    "preset": action("Choose preset", form=[field("preset", "Preset", options=list(sets))]),
                    "save": action("Save as preset", form=[field("name", "Name", "My headphones")]),
                    **({"drop": action("Delete preset", form=[field("preset", "Preset", options=list(data["own"]))])} if data["own"] else {})},
        "toolbar": ["off" if on else "on", "preset", "save"] + (["drop"] if data["own"] else []),
        "summary": f"{'On' if on else 'Off'}. {name}. Works on whichever output is in use",
    }


def detail(id):
    return {"lines": [["Pitch", f"{BANDS[int(id)]} Hz"]],
            "text": "Boosting a band turns the rest down a little, so that loud parts don't distort."}


def act(name, id, form):
    data = choices()
    if name in ("on", "off"):
        if name == "on":
            CONFIG.parent.mkdir(parents=True, exist_ok=True)
            CONFIG.write_text(config(data["gains"]))
        switch(name == "on")
        return "The equalizer is on" if name == "on" else "The equalizer is off"
    sets = {**PRESETS, **data["own"]}
    if name == "preset":
        if form.get("preset") not in sets:
            raise ToolError("Choose a preset from the list")
        set_gains(sets[form["preset"]])
        return form["preset"]
    if name == "save":
        title = " ".join((form.get("name") or "").split())
        if not re.fullmatch(r"[\w -]{1,40}", title) or title in PRESETS:
            raise ToolError("Give a new name of letters, digits and spaces")
        data["own"][title] = data["gains"]
        store(data)
        return "Saved"
    if name == "drop":
        if data["own"].pop(form.get("preset"), None) is None:
            raise ToolError("Choose a preset from the list")
        store(data)
        return "Deleted"
    gains = list(data["gains"])
    if name == "slide":
        gains[int(id)] = round((float(form["slide"]) / 100 * 2 - 1) * LIMIT * 2) / 2
    elif name == "zero":
        gains[int(id)] = 0
    else:
        try:
            gains[int(id)] = float((form.get("value") or "").replace(",", "."))
        except ValueError:
            raise ToolError("Give a number") from None
        if not -LIMIT <= gains[int(id)] <= LIMIT:
            raise ToolError(f"Give a number from -{LIMIT} to {LIMIT}")
    set_gains(gains)
    return "Saved"
