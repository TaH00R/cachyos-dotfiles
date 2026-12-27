import subprocess
import re


def rgba(value, opacity=255):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"Invalid colour: {value}")

    return f"rgba({value[1:]}{opacity:02x})"


def apply(palette, mode):
    accent = rgba(palette["accent"])

    secondary = rgba(
        palette["secondary"]
    )

    inactive = rgba(
        palette["muted"],
        160
    )

    command = f"""
    hl.config({{
        general = {{
            col = {{
                active_border = {{
                    colors = {{
                        "{accent}",
                        "{secondary}"
                    }},
                    angle = 45
                }},
                inactive_border = "{inactive}"
            }}
        }}
    }})
    """

    result = subprocess.run(
        ["hyprctl", "eval", command],
        capture_output=True,
        text=True,
        timeout=5,
        check=True
    )

    return result.stdout.strip()