from adapters import hyprland
from adapters import kitty
from adapters import music
from adapters import rofi
from adapters import gtk
from adapters import qt


def apply_all(palette, mode, config):
    integrations = config.get(
        "integrations",
        {}
    )

    warnings = []

    modules = {
        "hyprland": hyprland,
        "music": music,
        "kitty": kitty,
        "rofi": rofi,
        "gtk": gtk,
        "qt": qt
    }

    for name, module in modules.items():
        if not integrations.get(name, True):
            continue

        if name in ("gtk", "qt"):
            if not integrations.get("system", True):
                continue

        try:
            module.apply(palette, mode)

        except Exception as error:
            warnings.append(
                f"{name}: {error}"
            )

    return warnings