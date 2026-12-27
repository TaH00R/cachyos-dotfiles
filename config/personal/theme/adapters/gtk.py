import re
import subprocess
from pathlib import Path

from adapters.kitty import write_atomic

HOME = Path.home()
CONFIG = HOME / ".config"


def set_setting(path, key, value):
    source = path.read_text() if path.exists() else "[Settings]\n"

    pattern = rf"(?m)^{re.escape(key)}\s*=.*$"

    if re.search(pattern, source):
        source = re.sub(
            pattern,
            lambda _: f"{key}={value}",
            source
        )
    else:
        source = source.rstrip() + f"\n{key}={value}\n"

    write_atomic(path, source)


def render_colours(palette):
    return {
        "accent_color": palette["accent"],
        "accent_bg_color": palette["accent"],
        "accent_fg_color": palette["accentForeground"],

        "window_bg_color": palette["background"],
        "window_fg_color": palette["foreground"],

        "view_bg_color": palette["background"],
        "view_fg_color": palette["foreground"],

        "headerbar_bg_color": palette["surface"],
        "headerbar_fg_color": palette["foreground"],
        "headerbar_backdrop_color": palette["mantle"],
        "headerbar_border_color": palette["divider"],

        "sidebar_bg_color": palette["mantle"],
        "sidebar_fg_color": palette["foreground"],
        "sidebar_backdrop_color": palette["mantle"],
        "sidebar_border_color": palette["divider"],

        "secondary_sidebar_bg_color": palette["surface"],
        "secondary_sidebar_fg_color": palette["foreground"],

        "card_bg_color": palette["surface"],
        "card_fg_color": palette["foreground"],

        "dialog_bg_color": palette["surface"],
        "dialog_fg_color": palette["foreground"],

        "popover_bg_color": palette["elevated"],
        "popover_fg_color": palette["foreground"],

        "thumbnail_bg_color": palette["surface"],
        "thumbnail_fg_color": palette["foreground"],

        "destructive_color": palette["danger"],
        "error_color": palette["danger"],
        "success_color": palette["success"],
        "warning_color": palette["warning"]
    }


def apply(palette, mode):
    dark = mode == "dark"

    theme = "adw-gtk3-dark" if dark else "adw-gtk3"
    preference = "prefer-dark" if dark else "prefer-light"

    colours = render_colours(palette)

    named = "\n".join(
        f"@define-color {key} {value};"
        for key, value in colours.items()
    )

    variables = "\n".join(
        f"    --{key.replace('_', '-')}: {value};"
        for key, value in colours.items()
    )

    gtk3 = CONFIG / "gtk-3.0"
    gtk4 = CONFIG / "gtk-4.0"

    write_atomic(
        gtk3 / "adaptive.css",
        named + "\n"
    )

    write_atomic(
        gtk4 / "adaptive.css",
        named + "\n\n:root {\n" + variables + "\n}\n"
    )

    for directory in (gtk3, gtk4):
        write_atomic(
            directory / "gtk.css",
            '@import url("adaptive.css");\n'
        )

        set_setting(
            directory / "settings.ini",
            "gtk-application-prefer-dark-theme",
            "1" if dark else "0"
        )

    set_setting(
        gtk3 / "settings.ini",
        "gtk-theme-name",
        theme
    )

    settings = {
        "gtk-theme": theme,
        "color-scheme": preference
    }

    for key, value in settings.items():
        subprocess.run(
            [
                "gsettings",
                "set",
                "org.gnome.desktop.interface",
                key,
                value
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=5
        )