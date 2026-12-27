from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from colors import (
    rgb_to_oklab,
    oklab_to_oklch,
    oklab_to_linear,
    rgb_to_hex,
    encode
)


def cluster_pixels(pixels, clusters):
    unique, weights = np.unique(
        pixels,
        axis=0,
        return_counts=True
    )

    labs = rgb_to_oklab(
        unique.astype(float) / 255
    )

    weights = weights.astype(float)

    clusters = min(
        clusters,
        len(unique)
    )

    centers = [
        labs[np.argmax(weights)]
    ]

    distances = np.full(
        len(labs),
        np.inf
    )

    for _ in range(1, clusters):
        distance = np.sum(
            (labs - centers[-1]) ** 2,
            axis=1
        )

        distances = np.minimum(
            distances,
            distance
        )

        index = np.argmax(
            distances * weights
        )

        centers.append(labs[index])

    centers = np.array(centers)

    for _ in range(30):
        distance = np.sum(
            (
                labs[:, None, :]
                - centers[None, :, :]
            ) ** 2,
            axis=2
        )

        labels = np.argmin(
            distance,
            axis=1
        )

        updated = centers.copy()

        for index in range(clusters):
            selected = labels == index

            if np.any(selected):
                updated[index] = np.average(
                    labs[selected],
                    axis=0,
                    weights=weights[selected]
                )

        movement = np.max(
            np.linalg.norm(
                updated - centers,
                axis=1
            )
        )

        centers = updated

        if movement < 0.0001:
            break

    distance = np.sum(
        (
            labs[:, None, :]
            - centers[None, :, :]
        ) ** 2,
        axis=2
    )

    labels = np.argmin(
        distance,
        axis=1
    )

    result = []

    for index, center in enumerate(centers):
        count = weights[
            labels == index
        ].sum()

        if count == 0:
            continue

        lightness, chroma, hue = (
            oklab_to_oklch(center)
        )

        result.append({
            "hex": rgb_to_hex(
                encode(oklab_to_linear(center))
            ),
            "lightness": float(lightness),
            "chroma": float(chroma),
            "hue": float(hue),
            "weight": float(
                count / weights.sum()
            )
        })

    return sorted(
        result,
        key=lambda item: item["weight"],
        reverse=True
    )


def analyze(path, sample_size=128, clusters=8):
    path = Path(path).expanduser().resolve()

    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)

        image = ImageOps.fit(
            image.convert("RGB"),
            (sample_size, round(sample_size * 9 / 16)),
            method=Image.Resampling.LANCZOS
        )

        pixels = np.asarray(image).reshape(-1, 3)

    labs = rgb_to_oklab(
        pixels.astype(float) / 255
    )

    lightness = labs[:, 0]

    dominant = cluster_pixels(
        pixels,
        clusters
    )

    candidates = [
        item for item in dominant
        if item["chroma"] >= 0.025
        and 0.15 < item["lightness"] < 0.95
    ]

    def score(item):
        return (
            item["weight"] ** 0.45
            * item["chroma"] ** 0.8
            * (
                1 - abs(
                    item["lightness"] - 0.60
                )
            )
        )

    accent = max(
        candidates,
        key=score
    ) if candidates else {
        "hex": "#a5c9e8",
        "lightness": 0.81,
        "chroma": 0.065,
        "hue": 245.0,
        "weight": 0.0
    }

    return {
        "wallpaper": str(path),
        "samples": len(pixels),
        "meanLightness": float(lightness.mean()),
        "medianLightness": float(
            np.median(lightness)
        ),
        "brightCoverage": float(
            np.mean(lightness > 0.65)
        ),
        "darkCoverage": float(
            np.mean(lightness < 0.40)
        ),
        "dominant": dominant,
        "accent": accent
    }