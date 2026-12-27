import re
from pathlib import Path

from adapters.kitty import write_atomic

THEME = (
    Path.home()
    / ".config/personal/ui/launcher/launcher.rasi"
)


def apply(palette, mode):
    source = THEME.read_text()

    colours = {
        "crust": palette["crust"],
        "mantle": palette["mantle"],
        "base": palette["background"],
        "surface": palette["surface"],
        "border": palette["divider"],
        "text": palette["foreground"],
        "subtext": palette["muted"],
        "mauve": palette["accent"]
    }

    for key, value in colours.items():
        source, count = re.subn(
            rf"(\b{key}:\s*)#[0-9a-fA-F]{{6}};",
            lambda match:
                match.group(1) + value + ";",
            source,
            count=1
        )

        if count != 1:
            raise RuntimeError(
                f"Rofi colour variable missing: {key}"
            )

    write_atomic(THEME, source)