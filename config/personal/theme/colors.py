import math
import numpy as np

M1 = np.array([
    [0.4122214708, 0.5363325363, 0.0514459929],
    [0.2119034982, 0.6806995451, 0.1073969566],
    [0.0883024619, 0.2817188376, 0.6299787005]
])

M2 = np.array([
    [0.2104542553, 0.7936177850, -0.0040720468],
    [1.9779984951, -2.4285922050, 0.4505937099],
    [0.0259040371, 0.7827717662, -0.8086757660]
])

M1_INV = np.linalg.inv(M1)
M2_INV = np.linalg.inv(M2)


def linearize(rgb):
    rgb = np.asarray(rgb, dtype=float)

    return np.where(
        rgb <= 0.04045,
        rgb / 12.92,
        ((rgb + 0.055) / 1.055) ** 2.4
    )


def encode(rgb):
    rgb = np.clip(rgb, 0, 1)

    return np.where(
        rgb <= 0.0031308,
        rgb * 12.92,
        1.055 * rgb ** (1 / 2.4) - 0.055
    )


def rgb_to_oklab(rgb):
    linear = linearize(rgb)
    lms = linear @ M1.T

    return np.cbrt(lms) @ M2.T


def oklab_to_linear(lab):
    lab = np.asarray(lab, dtype=float)
    lms = (lab @ M2_INV.T) ** 3

    return lms @ M1_INV.T


def oklab_to_oklch(lab):
    lab = np.asarray(lab)

    lightness = lab[..., 0]
    chroma = np.hypot(lab[..., 1], lab[..., 2])

    hue = np.degrees(
        np.arctan2(lab[..., 2], lab[..., 1])
    ) % 360

    return np.stack(
        [lightness, chroma, hue],
        axis=-1
    )


def oklch_to_oklab(lightness, chroma, hue):
    angle = math.radians(hue)

    return np.array([
        lightness,
        chroma * math.cos(angle),
        chroma * math.sin(angle)
    ])


def rgb_to_hex(rgb):
    values = np.rint(
        np.clip(rgb, 0, 1) * 255
    ).astype(int)

    return "#" + "".join(
        f"{value:02x}" for value in values
    )


def hex_to_rgb(value):
    value = value.lstrip("#")

    if len(value) != 6:
        raise ValueError("Expected six-digit RGB colour")

    return np.array([
        int(value[i:i + 2], 16) / 255
        for i in (0, 2, 4)
    ])


def hex_to_oklch(value):
    return oklab_to_oklch(
        rgb_to_oklab(hex_to_rgb(value))
    )


def in_gamut(rgb):
    return bool(
        np.all(rgb >= -1e-7)
        and np.all(rgb <= 1 + 1e-7)
    )


def colour(lightness, chroma, hue):
    lightness = float(np.clip(lightness, 0, 1))
    chroma = max(0, float(chroma))

    rgb = oklab_to_linear(
        oklch_to_oklab(lightness, chroma, hue)
    )

    if in_gamut(rgb):
        return rgb_to_hex(encode(rgb))

    low = 0.0
    high = chroma

    for _ in range(24):
        middle = (low + high) / 2

        candidate = oklab_to_linear(
            oklch_to_oklab(lightness, middle, hue)
        )

        if in_gamut(candidate):
            low = middle
        else:
            high = middle

    rgb = oklab_to_linear(
        oklch_to_oklab(lightness, low, hue)
    )

    return rgb_to_hex(encode(rgb))


def luminance(value):
    rgb = linearize(hex_to_rgb(value))

    return float(
        rgb @ np.array([0.2126, 0.7152, 0.0722])
    )


def contrast(first, second):
    a = luminance(first)
    b = luminance(second)

    return (max(a, b) + 0.05) / (
        min(a, b) + 0.05
    )


def ensure_contrast(value, backgrounds, minimum, dark):
    if isinstance(backgrounds, str):
        backgrounds = [backgrounds]

    if all(
        contrast(value, bg) >= minimum
        for bg in backgrounds
    ):
        return value

    lightness, chroma, hue = hex_to_oklch(value)

    endpoint = 1.0 if dark else 0.0

    for candidate_l in np.linspace(
        lightness, endpoint, 256
    ):
        candidate = colour(
            candidate_l, chroma, hue
        )

        if all(
            contrast(candidate, bg) >= minimum
            for bg in backgrounds
        ):
            return candidate

    raise ValueError(
        f"Cannot achieve contrast ratio {minimum}"
    )


def alpha(value, opacity):
    amount = round(
        np.clip(opacity, 0, 1) * 255
    )

    return f"#{amount:02x}{value.lstrip('#')}"