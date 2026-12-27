import json
from pathlib import Path

home = Path.home()
state = home / ".local/state/personal/theme/theme.json"
root = home / ".config/personal/lockscreen"
root.mkdir(parents=True, exist_ok=True)

palette = {
    "crust": "#11111b",
    "surface": "#313244",
    "foreground": "#cdd6f4",
    "secondary": "#bac2de",
    "muted": "#9399b2",
    "accent": "#b4befe",
    "danger": "#f38ba8",
    "warning": "#f9e2af"
}

wallpaper = ""

try:
    theme = json.loads(state.read_text())
    palette.update(theme.get("palette", {}))
    wallpaper = theme.get("wallpaper", "")
except (OSError, ValueError):
    pass

def rgba(key, alpha="ff"):
    return "rgba(" + palette[key].lstrip("#")[:6] + alpha + ")"

if not isinstance(wallpaper, str):
    wallpaper = ""

if wallpaper and not Path(wallpaper).is_file():
    wallpaper = ""

if any(c in wallpaper for c in "\n\r#{}$"):
    wallpaper = ""

config = f"""
general {{
    hide_cursor = true
    ignore_empty_input = true
}}

background {{
    monitor =
    path = {wallpaper}
    color = {rgba("crust")}
    blur_passes = 3
    blur_size = 8
    noise = 0.008
    contrast = 0.9
    brightness = 0.55
    vibrancy = 0.15
}}

label {{
    monitor =
    text = $TIME
    color = rgba(ffffffff)
    font_size = 108
    font_family = Inter Light
    position = 0, 145
    halign = center
    valign = center
}}

label {{
    monitor =
    text = cmd[update:60000] date '+%A, %d %B'
    color = rgba(eeeeeeee)
    font_size = 17
    font_family = Inter Medium
    position = 0, 65
    halign = center
    valign = center
}}

label {{
    monitor =
    text = $USER
    color = rgba(ffffffff)
    font_size = 15
    font_family = Inter Medium
    position = 0, -55
    halign = center
    valign = center
}}

input-field {{
    monitor =
    size = 320, 52
    outline_thickness = 1
    dots_size = 0.22
    dots_spacing = 0.30
    dots_center = true
    outer_color = {rgba("accent", "aa")}
    inner_color = {rgba("crust", "d9")}
    font_color = rgba(ffffffff)
    fade_on_empty = false
    placeholder_text = Enter password
    rounding = 26
    check_color = {rgba("warning")}
    fail_color = {rgba("danger")}
    fail_text = $FAIL
    position = 0, -110
    halign = center
    valign = center
}}



label {{
    monitor =
    text = cmd[update:30000] python3 {root}/battery.py
    color = rgba(eeeeeeee)
    font_size = 12
    font_family = Inter Medium
    position = -30, -25
    halign = right
    valign = top
}}

label {{
    monitor =
    text = C A C H Y O S
    color = rgba(ddddddbb)
    font_size = 11
    font_family = Inter Medium
    position = 30, 25
    halign = left
    valign = bottom
}}
"""


config += f"""
label {{
    monitor =
    text = cmd[update:3000] python3 {root}/spotify.py title
    color = rgba(ffffffff)
    font_size = 18
    font_family = Inter Medium
    position = 0, -200
    halign = center
    valign = center
}}

label {{
    monitor =
    text = cmd[update:3000] python3 {root}/spotify.py artist
    color = rgba(ddddddcc)
    font_size = 13
    font_family = Inter
    position = 0, -230
    halign = center
    valign = center
}}

label {{
    monitor =
    text = cmd[update:3000] python3 {root}/spotify.py status
    color = {rgba("accent")}
    font_size = 9
    font_family = Inter Medium
    position = 0, -255
    halign = center
    valign = center
}}
"""

config = config.replace("##dddddd", "#dddddd")

destination = root / "hyprlock.conf"
temporary = root / "hyprlock.tmp"
temporary.write_text(config)
temporary.replace(destination)
