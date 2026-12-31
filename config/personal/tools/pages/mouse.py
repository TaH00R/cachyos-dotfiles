"""Mouse, touchpad and pointer settings, for all devices or one."""

import re
from pathlib import Path

from common import HOME, ToolError, action, column, field, row, run
from hypr import ctl, edit_state, load_state
from pages import config

NAMES = {
    "input:sensitivity": "Speed", "input:accel_profile": "Acceleration", "input:natural_scroll": "Mouse: natural scrolling",
    "input:scroll_factor": "Mouse: scroll speed", "input:left_handed": "Left-handed buttons",
    "input:follow_mouse": "Focus follows the pointer", "input:mouse_refocus": "Refocus when the pointer moves",
    "input:touchpad:natural_scroll": "Touchpad: natural scrolling", "input:touchpad:scroll_factor": "Touchpad: scroll speed",
    "input:touchpad:tap-to-click": "Touchpad: tap to click", "input:touchpad:disable_while_typing": "Touchpad: off while typing",
    "input:touchpad:clickfinger_behavior": "Touchpad: two-finger click is right click", "input:touchpad:drag_lock": "Touchpad: drag lock",
    "input:touchpad:middle_button_emulation": "Touchpad: both buttons are middle click",
    "cursor:inactive_timeout": "Hide the pointer after (seconds)", "cursor:hide_on_key_press": "Hide the pointer while typing",
    "cursor:no_warps": "Never move the pointer by itself", "misc:middle_click_paste": "Middle click pastes",
}
PROFILES = {"Same as all": "", "Adaptive": "adaptive", "None": "flat"}


def themes():
    found = set()
    for base in (HOME / ".icons", HOME / ".local/share/icons", Path("/usr/share/icons")):
        if base.is_dir():
            found |= {p.name for p in base.iterdir() if (p / "cursors").is_dir() and re.fullmatch(r"[\w .+-]+", p.name)}
    return sorted(found)


def load(opts):
    state = load_state()
    options = config.catalogue()
    rows, actions = config.rows_for({k: options[k] for k in NAMES if k in options}, state["settings"], NAMES)
    for item in rows:
        item["tags"] = ["all"]
    actions["pick:profile"] = action("Change", form=[field("value", "Acceleration", options=["Adaptive", "None"])])
    for item in rows:
        if item["id"] == "input:accel_profile":
            item["actions"][0] = "pick:profile"
            item["cells"]["value"] = {"flat": "None", "adaptive": "Adaptive", "": "Adaptive"}.get(item["cells"]["value"], "Custom")
    actions.update(
        device=action("Change", form=[
            field("speed", "Speed", "-1 to 1, empty for the same as all"),
            field("profile", "Acceleration", options=list(PROFILES), value="Same as all"),
            field("scroll", "Scroll speed", "1 is normal, empty for the same as all"),
            field("natural", "Natural scrolling", options=["Same as all", "On", "Off"], value="Same as all"),
            field("left", "Left-handed", options=["Same as all", "On", "Off"], value="Same as all")]),
        forget=action("Undo my change"),
        cursor=action("Pointer theme", form=[field("theme", "Theme", options=themes()), field("size", "Size", "24", value="24")]))
    for name in dict.fromkeys([d["name"] for d in ctl("devices")["mice"]] + list(state["devices"])):
        spec = state["devices"].get(name, {})
        yes = {True: "On", False: "Off", None: "Same as all"}
        rows.append(row(
            "device:" + name, {"name": name.replace("-", " "), "section": "Device", "value": "Own settings" if spec else "Same as all",
                               "default": "", "about": ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in spec.items())},
            None, "ok" if spec else "", ["device"], ["device"] + (["forget"] if spec else []),
            {"speed": str(spec.get("sensitivity", "")), "scroll": str(spec.get("scroll_factor", "")),
             "profile": next((k for k, v in PROFILES.items() if v and v == spec.get("accel_profile")), "Same as all"),
             "natural": yes[spec.get("natural_scroll")], "left": yes[spec.get("left_handed")]}))
    return {
        "columns": [column("name", "Setting", 330), column("value", "Now", 150), column("default", "Default", 110),
                    column("about", "What it does")],
        "rows": rows, "actions": actions, "toolbar": ["cursor"], "activate": ["on", "off", "set", "device"],
        "filters": [["all", "All mice"], ["device", "One device"]], "summary": "",
    }


def detail(id):
    if id.startswith("device:"):
        return {"lines": [["Name", id[7:]]], "text": "These settings apply to this device only."}
    return config.detail(id)


def ranged(text, low, high, name):
    if not (text or "").strip():
        return None
    value = config.number(text)
    if not low <= value <= high:
        raise ToolError(f"{name} must be from {low} to {high}")
    return value


def act(name, id, form):
    if name == "cursor":
        theme, size = form.get("theme"), form.get("size") or ""
        if theme not in themes():
            raise ToolError("Choose a theme from the list")
        if not size.isdigit() or not 12 <= int(size) <= 128:
            raise ToolError("Give a size from 12 to 128")
        edit_state(lambda state: state.__setitem__("cursor", {"theme": theme, "size": int(size)}))
        run("hyprctl", "setcursor", theme, size)
        return "Saved. Open programs may keep the old pointer until they restart."
    if name == "pick:profile":
        value = {"Adaptive": "adaptive", "None": "flat"}.get(form.get("value"))
        if not value:
            raise ToolError("Choose one")
        edit_state(lambda state: state["settings"].__setitem__("input:accel_profile", value))
        return "Saved"
    if not id.startswith("device:"):
        return config.act(name, id, form)
    device, yes = id[7:], {"On": True, "Off": False}
    spec = {} if name == "forget" else {
        "sensitivity": ranged(form.get("speed"), -1, 1, "Speed"), "accel_profile": PROFILES.get(form.get("profile")) or None,
        "scroll_factor": ranged(form.get("scroll"), 0.05, 20, "Scroll speed"), "natural_scroll": yes.get(form.get("natural")),
        "left_handed": yes.get(form.get("left"))}
    spec = {k: v for k, v in spec.items() if v is not None}

    def change(state):
        state["devices"].pop(device, None)
        if spec:
            state["devices"][device] = spec
    edit_state(change)
    return "Saved"
