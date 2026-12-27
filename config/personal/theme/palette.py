import math

from colors import (
    colour,
    contrast,
    ensure_contrast,
    hex_to_oklch,
    alpha
)


def generate(analysis, mode, config):
    dark = mode == "dark"

    settings = config.get("palette", {})

    source = analysis["accent"]

    hue = source["hue"]

    dominant = analysis["dominant"]

    surface_a = sum(
        item["weight"]
        * item["chroma"]
        * math.cos(math.radians(item["hue"]))
        for item in dominant
    )

    surface_b = sum(
        item["weight"]
        * item["chroma"]
        * math.sin(math.radians(item["hue"]))
        for item in dominant
    )

    surface_hue = (
        math.degrees(math.atan2(surface_b, surface_a))
        % 360
    )

    if math.hypot(surface_a, surface_b) < 0.005:
        surface_hue = hue

    accent_override = config.get(
        "accent",
        "auto"
    )

    if accent_override != "auto":
        _, override_chroma, hue = (
            hex_to_oklch(accent_override)
        )
    else:
        override_chroma = None

    neutral = settings.get(
        "neutralChroma",
        0.025
    )

    accent_chroma = settings.get(
        "accentChroma",
        0.13
    )

    if override_chroma is not None:
        accent_chroma = float(override_chroma)

    minimum = settings.get(
        "minimumTextContrast",
        4.5
    )

    strong = settings.get(
        "minimumStrongTextContrast",
        7.0
    )

    def tone(lightness, scale=1):
        return colour(
            lightness,
            neutral * scale,
            surface_hue
        )

    if dark:
        palette = {
            "crust": tone(0.13, 0.6),
            "mantle": tone(0.17, 0.8),
            "background": tone(0.21),
            "surface": tone(0.26),
            "elevated": tone(0.30),
            "hover": tone(0.34),
            "pressed": tone(0.38),
            "divider": tone(0.36),
            "foreground": tone(0.94, 0.4),
            "secondary": tone(0.83, 0.7),
            "muted": tone(0.69),
            "subtle": tone(0.55)
        }

        accent_l = 0.79
        semantic_l = 0.79

    else:
        palette = {
            "crust": tone(0.88, 0.6),
            "mantle": tone(0.91, 0.8),
            "background": tone(0.97, 0.5),
            "surface": tone(0.94),
            "elevated": tone(0.91),
            "hover": tone(0.88),
            "pressed": tone(0.85),
            "divider": tone(0.80),
            "foreground": tone(0.20, 0.6),
            "secondary": tone(0.33),
            "muted": tone(0.45),
            "subtle": tone(0.53)
        }

        accent_l = 0.44
        semantic_l = 0.45

    surfaces = [
        palette[key]
        for key in (
            "background",
            "surface",
            "elevated",
            "hover",
            "pressed"
        )
    ]

    for key in (
        "foreground",
        "secondary",
        "muted"
    ):
        palette[key] = ensure_contrast(
            palette[key],
            surfaces,
            strong if key == "foreground"
            else minimum,
            dark
        )

    palette["accent"] = ensure_contrast(
        colour(
            accent_l,
            accent_chroma,
            hue
        ),
        surfaces,
        minimum,
        dark
    )

    palette["accentForeground"] = max(
        ("#ffffff", "#000000"),
        key=lambda value: contrast(
            value,
            palette["accent"]
        )
    )

    semantic = {
        "success": (0.10, 145),
        "danger": (0.13, 25),
        "warning": (0.12, 85)
    }

    for key, (chroma, semantic_hue) in semantic.items():
        palette[key] = ensure_contrast(
            colour(
                semantic_l,
                chroma,
                semantic_hue
            ),
            surfaces,
            minimum,
            dark
        )

    palette.update({
        "calendarBackground":
            alpha(palette["background"], 0.86),

        "calendarSurface":
            alpha(palette["surface"], 0.70),

        "translucentBorder":
            alpha(palette["divider"], 0.53),

        "popupBackground":
            alpha(palette["background"], 0.90),

        "cardBackground":
            alpha(palette["surface"], 0.76),

        "cardBorder":
            alpha(palette["divider"], 0.40),

        "centreBackground":
            alpha(palette["background"], 0.86),

        "historyBackground":
            alpha(palette["mantle"], 0.70),

        "historyHover":
            alpha(palette["surface"], 0.85),

        "selectedSurface":
            colour(
                0.32 if dark else 0.90,
                accent_chroma * 0.30,
                hue
            ),

        "overlay": "#99000000"
    })

    heatmap_lightness = (
        [0.27, 0.34, 0.45, 0.60, 0.78]
        if dark else
        [0.91, 0.83, 0.70, 0.55, 0.39]
    )

    palette["contributions"] = [
        colour(
            lightness,
            0.015 if index == 0
            else 0.09 + index * 0.012,
            hue
        )
        for index, lightness
        in enumerate(heatmap_lightness)
    ]

    return palette