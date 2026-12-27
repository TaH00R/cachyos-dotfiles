import os
import signal
import tempfile
from pathlib import Path

HOME = Path.home()

THEME = HOME / ".config/kitty/themes/adaptive.conf"

MATRIX_THEME = (
    HOME / ".config/personal/theme/matrix.conf"
)


def write_atomic(path, content):
    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with tempfile.NamedTemporaryFile(
        mode="w",
        dir=path.parent,
        delete=False
    ) as file:
        file.write(content)
        temporary = Path(file.name)

    os.replace(temporary, path)


def blend(first, second, amount):
    a = bytes.fromhex(first.lstrip("#"))
    b = bytes.fromhex(second.lstrip("#"))

    return "#" + "".join(
        f"{round(x + (y - x) * amount):02x}"
        for x, y in zip(a, b)
    )


def render(values):
    return "\n".join(
        f"{key} {value}"
        for key, value in values.items()
    ) + "\n"


def reload_terminals():
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue

        try:
            if proc.stat().st_uid != os.getuid():
                continue

            if (proc / "comm").read_text().strip() != "kitty":
                continue

            os.kill(
                int(proc.name),
                signal.SIGUSR1
            )

        except (OSError, ValueError):
            continue


def apply(palette, mode):
    background = palette["background"]
    foreground = palette["foreground"]
    accent = palette["accent"]

    from colors import colour, ensure_contrast

    dark = mode == "dark"

    def terminal_colour(hue, bright=False):
        lightness = (
            0.85 if bright else 0.76
        ) if dark else (
            0.37 if bright else 0.44
        )

        return ensure_contrast(
            colour(lightness, 0.12, hue),
            background,
            4.5,
            dark
        )

    values = {
        "background": background,
        "foreground": foreground,
        "background_opacity": 0.70,
    "dynamic_background_opacity": "yes",

        "cursor": accent,
        "cursor_text_color":
            palette["accentForeground"],

        "selection_background": accent,
        "selection_foreground":
            palette["accentForeground"],

        "url_color": accent,

        "active_border_color": accent,
        "inactive_border_color": palette["divider"],

        "active_tab_background": accent,
        "active_tab_foreground":
            palette["accentForeground"],

        "inactive_tab_background":
            palette["surface"],

        "inactive_tab_foreground":
            palette["secondary"],

        "tab_bar_background": palette["mantle"],

        "color0": palette["mantle"],
        "color1": palette["danger"],
        "color2": palette["success"],
        "color3": palette["warning"],
        "color4": terminal_colour(250),
        "color5": terminal_colour(310),
        "color6": terminal_colour(195),
        "color7": palette["secondary"],

        "color8": palette["muted"],
        "color9": terminal_colour(25, True),
        "color10": terminal_colour(145, True),
        "color11": terminal_colour(85, True),
        "color12": terminal_colour(250, True),
        "color13": terminal_colour(310, True),
        "color14": terminal_colour(195, True),
        "color15": foreground
    }

    write_atomic(
        THEME,
        render(values)
    )

    matrix_background = palette["crust"]

    matrix = {
        "background": matrix_background,
        "foreground": accent,

        "color0": matrix_background,
        "color8": matrix_background,

        "color6": blend(
            matrix_background,
            accent,
            0.75
        ),

        "color14": blend(
            accent,
            foreground,
            0.45
        ),

        "cursor": accent,
        "background_opacity": 1.0
    }

    write_atomic(
        MATRIX_THEME,
        render(matrix)
    )

    reload_terminals()