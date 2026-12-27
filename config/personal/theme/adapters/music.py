from pathlib import Path

from adapters.kitty import render, write_atomic

THEME = Path.home() / ".config/personal/theme/music.conf"


def apply(palette, mode):
    """Colours for the music player's terminal. The names it uses are in
    ~/.config/spotify-player/theme.toml. Runs before the kitty adapter, which
    tells every open terminal to reload."""
    low, middle, high = palette["contributions"][2:5]

    write_atomic(THEME, render({
        "background": palette["background"],
        "foreground": palette["foreground"],
        "cursor": palette["accent"],
        "selection_background": palette["accent"],
        "selection_foreground": palette["accentForeground"],

        "color0": palette["selectedSurface"],
        "color1": palette["danger"],
        "color2": palette["success"],
        "color3": palette["warning"],
        "color4": palette["accent"],
        "color5": palette["subtle"],
        "color6": palette["secondary"],
        "color7": palette["muted"],

        "color8": palette["divider"],
        "color9": palette["danger"],
        "color10": palette["success"],
        "color11": palette["warning"],
        "color12": low,
        "color13": high,
        "color14": middle,
        "color15": palette["foreground"]
    }))
