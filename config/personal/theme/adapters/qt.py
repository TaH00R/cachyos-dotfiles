import re
from pathlib import Path

from adapters.kitty import write_atomic

HOME = Path.home()
CONFIG = HOME / ".config"


def argb(colour):
    return "#ff" + colour.lstrip("#")


def palette_roles(p, disabled=False):
    foreground = p["muted"] if disabled else p["foreground"]
    accent = p["surface"] if disabled else p["accent"]

    selected = (
        p["muted"]
        if disabled
        else p["accentForeground"]
    )

    return [
        foreground,
        p["surface"],
        p["hover"],
        p["elevated"],
        p["mantle"],
        p["divider"],
        foreground,
        p["foreground"],
        foreground,
        p["background"],
        p["background"],
        p["crust"],
        accent,
        selected,
        p["accent"],
        p["secondary"],
        p["surface"],
        p["background"],
        p["elevated"],
        foreground,
        p["muted"]
    ]


def render_palette(palette, version):
    active = palette_roles(palette)
    disabled = palette_roles(palette, True)
    inactive = palette_roles(palette)

    if version == 6:
        active.append(palette["accent"])
        inactive.append(palette["accent"])
        disabled.append(palette["surface"])

    groups = {
        "active_colors": active,
        "disabled_colors": disabled,
        "inactive_colors": inactive
    }

    lines = ["[ColorScheme]"]

    for key, colours in groups.items():
        values = ", ".join(
            argb(colour)
            for colour in colours
        )

        lines.append(f"{key}={values}")

    return "\n".join(lines) + "\n"


def update_section(source, section, values):
    pattern = (
        rf"(?ms)^\[{re.escape(section)}\]\s*\n"
        r"(.*?)(?=^\[|\Z)"
    )

    match = re.search(pattern, source)

    if match is None:
        source = (
            source.rstrip()
            + f"\n\n[{section}]\n"
            + "\n".join(
                f"{key}={value}"
                for key, value in values.items()
            )
            + "\n"
        )

        return source

    body = match.group(1)

    for key, value in values.items():
        setting = rf"(?m)^{re.escape(key)}=.*$"

        if re.search(setting, body):
            body = re.sub(
                setting,
                lambda _: f"{key}={value}",
                body
            )
        else:
            body = body.rstrip() + f"\n{key}={value}\n"

    return (
        source[:match.start(1)]
        + body.rstrip()
        + "\n\n"
        + source[match.end(1):]
    )


def apply(palette, mode):
    for version in (5, 6):
        directory = CONFIG / f"qt{version}ct"

        scheme = directory / "colors/adaptive.conf"

        write_atomic(
            scheme,
            render_palette(palette, version)
        )

        configuration = directory / f"qt{version}ct.conf"

        source = (
            configuration.read_text()
            if configuration.exists()
            else ""
        )

        source = update_section(
            source,
            "Appearance",
            {
                "color_scheme_path": str(scheme),
                "custom_palette": "true",
                "style": "Fusion"
            }
        )

        write_atomic(
            configuration,
            source
        )