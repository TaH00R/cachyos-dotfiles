#!/usr/bin/env python3
"""fastfetch for the ambient terminal, with the moon and swatches beside it."""

import base64
import colorsys
import fcntl
import json
import os
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unicodedata
import zlib

from pathlib import Path

HERE = Path(__file__).resolve().parent
OVERLAY = HERE / "overlay.png"

STATE = Path.home() / ".local/state/personal"
THEME = STATE / "theme/theme.json"
TINTED = STATE / "ambient/overlay"
TRACKER = HERE.parent / "session/tracker.py"

# The overlay's height, in rows, and the gap it keeps from the text.
OVERLAY_ROWS = 9
KEY_WIDTH = 10    # values start in this column

# The first module's row: the prompt line and a blank line come before it.
FIRST_ROW = 3

# --update exits with this when only a full redraw will do.
REDRAW = 3


PALETTE = {
    "accent": "#ad96b5",
    "danger": "#de9999",
    "warning": "#d9c29c",
    "pressed": "#414146",
    "foreground": "#e8e8ec",
    "contributions": ["#242428", "#263b30", "#3c624a", "#649672", "#a4c7ae"]
}


def rgb(value):
    return tuple(bytes.fromhex(value.lstrip("#")))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def load_theme():
    """The colour roles of ui/ambient/Theme.qml that the terminal uses."""
    palette = dict(PALETTE)

    try:
        palette.update(json.loads(THEME.read_text())["palette"])
    except (OSError, ValueError, KeyError):
        pass

    accent = rgb(palette["accent"])
    hue = colorsys.rgb_to_hls(*(c / 255 for c in accent))[0] * 360
    away = abs((hue - 5 + 540) % 360 - 180)

    return {
        "accent": accent,
        "now": rgb(palette["warning" if away < 40 else "danger"]),
        "text": rgb(palette["foreground"]),
        "track": rgb(palette["pressed"]),
        "levels": [rgb(value) for value in palette["contributions"]]
    }


def sgr(color):
    return "38;2;" + ";".join(map(str, color))


def tinted_overlay(theme):
    """overlay.png is a mask: colour the moon and swatches for this theme."""
    from PIL import Image, ImageDraw

    levels, now = theme["levels"], theme["now"]
    swatches = [theme["track"], levels[2], levels[3], theme["accent"],
                mix(levels[0], now, 0.7), now]

    key = zlib.crc32(repr((theme["accent"], swatches)).encode())
    path = TINTED.with_name(f"overlay-{key:08x}.png")

    if path.exists():
        return path

    mask = Image.open(OVERLAY).getchannel("A")
    width, height = mask.size
    moon = height * 190 // 262

    colors = Image.new("RGB", mask.size)
    draw = ImageDraw.Draw(colors)

    for y in range(moon):
        draw.line((0, y, width, y),
                  fill=mix(theme["accent"], now, y / (moon - 1)))

    for i, color in enumerate(swatches):
        draw.rectangle((width * i // 6, moon, width, height), fill=color)

    colors.putalpha(mask)

    for old in path.parent.glob("overlay-*.png"):
        old.unlink()

    partial = path.with_suffix(".tmp")
    colors.save(partial, "PNG")
    partial.replace(path)

    return path


def pid_file():
    return Path(os.environ["XDG_RUNTIME_DIR"]) / "personal-ambient-shell.pid"


def state_file():
    """What is on screen now, so an update can tell which lines changed."""
    return pid_file().with_name("personal-ambient-fetch.json")


def refresh():
    """Ask the ambient shell to update, if its prompt is still unused."""
    try:
        pid = int(pid_file().read_text())

        if Path(f"/proc/{pid}/comm").read_text().strip() == "zsh":
            os.kill(pid, signal.SIGUSR1)

    except (OSError, ValueError, KeyError):
        pass


def output(*command):
    try:
        return subprocess.run(
            command, capture_output=True, text=True, timeout=3
        ).stdout.strip()

    except (OSError, subprocess.TimeoutExpired):
        return ""


def session():
    try:
        seconds = json.loads(output(str(TRACKER), "status"))["session"]
    except (ValueError, KeyError):
        return "unknown"

    hours, minutes = seconds // 3600, seconds % 3600 // 60

    return f"{hours}h {minutes}m" if hours else f"{minutes}m"


def battery():
    for supply in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            level = (supply / "capacity").read_text().strip()
            status = (supply / "status").read_text().strip().lower()
        except OSError:
            continue

        return f"{level}%, {status}"

    return None


def playing():
    # The same choice as the player tile: Spotify, else whatever is playing.
    players = [
        line.split("\t")
        for line in output(
            "playerctl", "-a", "metadata", "--format",
            "{{playerName}}\t{{status}}\t{{artist}}\t{{title}}"
        ).splitlines()
        if line.count("\t") == 3
    ]

    chosen = (
        [p for p in players if "spotify" in p[0].lower()]
        or [p for p in players if p[1] == "Playing"]
    )

    if not chosen or chosen[0][1] != "Playing":
        return "nothing"

    return ", ".join(part for part in chosen[0][2:] if part)


def terminal_size():
    """(columns, cell width, cell height); cells are 0 when unknown."""
    try:
        rows, columns, width, height = struct.unpack("HHHH", fcntl.ioctl(
            sys.stdout, termios.TIOCGWINSZ, b"\0" * 8
        ))
        return columns, width / columns, height / rows

    except (OSError, ZeroDivisionError):
        return 80, 0, 0


def overlay_columns(cell_width, cell_height):
    if not cell_width or not OVERLAY.exists():
        return 0

    with OVERLAY.open("rb") as file:
        width, height = struct.unpack(">II", file.read(24)[16:])

    return -(-OVERLAY_ROWS * cell_height * width // (height * cell_width))


def draw_overlay(column, theme):
    path = base64.b64encode(str(tinted_overlay(theme)).encode()).decode()

    # From the row above (the prompt line), without moving the cursor.
    sys.stdout.write(
        f"\x1b7\x1b[A\x1b[{column}G"
        f"\x1b_Ga=T,f=100,t=f,q=2,C=1,r={OVERLAY_ROWS};{path}\x1b\\"
        "\x1b8"
    )


def cells(character):
    if unicodedata.combining(character):
        return 0
    return 2 if unicodedata.east_asian_width(character) in "WF" else 1


def clip(text, limit):
    """Shorten to fit in this many terminal cells."""
    text = "".join(c for c in text if c.isprintable())

    if sum(map(cells, text)) <= limit:
        return text

    kept, used = "", 0

    for character in text:
        used += cells(character)
        if used > limit - 1:
            break
        kept += character

    return kept + "…"


def live_values():
    """The lines that change while the terminal is open."""
    values = {"session": session()}

    if charge := battery():
        values["battery"] = charge

    values["playing"] = playing()

    return values


def layout():
    """(columns, overlay columns beside the text, columns for a value)."""
    columns, cell_width, cell_height = terminal_size()
    beside = int(overlay_columns(cell_width, cell_height))

    if columns < KEY_WIDTH + 20 + beside:
        beside = 0

    return columns, beside, columns - KEY_WIDTH - (beside + 3 if beside else 1)


def update():
    """Rewrite only the values that changed, where they stand."""
    theme = load_theme()
    columns, _, room = layout()

    try:
        shown = json.loads(state_file().read_text())
    except (OSError, ValueError, KeyError):
        sys.exit(REDRAW)

    values = {key: clip(value, room) for key, value in live_values().items()}

    if (shown["theme"] != repr(theme) or shown["columns"] != columns
            or shown["values"].keys() != values.keys()):
        sys.exit(REDRAW)

    changed = {
        key: value for key, value in values.items()
        if value != shown["values"][key]
    }

    if not changed:
        return

    # Fade in, without moving the cursor or touching the moon beside it.
    for step in (0.35, 0.7, 1):
        color = sgr(mix(theme["track"], theme["text"], step))
        sys.stdout.write("\x1b7" + "".join(
            f"\x1b[{shown['rows'][key]};{KEY_WIDTH}H"
            f"\x1b[{room}X\x1b[{color}m{value}\x1b[0m"
            for key, value in changed.items()
        ) + "\x1b8")
        sys.stdout.flush()

        if step < 1:
            time.sleep(0.05)

    shown["values"] = values
    state_file().write_text(json.dumps(shown))


def main():
    theme = load_theme()
    columns, beside, room = layout()
    values = {key: clip(value, room) for key, value in live_values().items()}

    def custom(key, value):
        # Braces are fastfetch format syntax.
        return {"type": "custom", "key": key,
                "format": value.replace("{", "{{")}

    modules = [
        {"type": "os", "key": "os", "format": "{name}"},
        {"type": "wm", "key": "wm", "format": "{pretty-name}"},
        *(custom(key, value) for key, value in values.items())
    ]

    config = {
        "logo": {"type": "none"},
        "display": {
            "pipe": False,
            "separator": "",
            "brightColor": False,
            "key": {"width": KEY_WIDTH},
            "color": {
                "keys": sgr(theme["accent"]),
                "output": sgr(theme["text"])
            }
        },
        "modules": modules
    }

    with tempfile.NamedTemporaryFile("w", suffix=".jsonc") as file:
        json.dump(config, file)
        file.flush()

        text = output("/usr/bin/fastfetch", "--config", file.name)

    if beside and sys.stdout.isatty():
        draw_overlay(columns - beside, theme)

    print(f"\n{text}\n\n", end="", flush=True)

    # Only the ambient shell's own drawing starts at the top of the screen.
    if "--draw" in sys.argv:
        path = state_file()
        path.unlink(missing_ok=True)

        if len(text.splitlines()) == len(modules):
            path.write_text(json.dumps({
                "theme": repr(theme),
                "columns": columns,
                "values": values,
                "rows": {
                    module["key"]: FIRST_ROW + i
                    for i, module in enumerate(modules)
                }
            }))


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        refresh()
    elif "--update" in sys.argv:
        update()
    elif "--prompt" in sys.argv:
        theme = load_theme()
        print(*("#" + bytes(theme[role]).hex() for role in ("now", "accent")))
    else:
        main()
