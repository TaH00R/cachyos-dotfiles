#!/usr/bin/env python3

import argparse
import json
import os
import subprocess
import tempfile
import time

from pathlib import Path

from extractor import analyze
from classifier import classify
from palette import generate
from colors import contrast


BASE = Path(__file__).resolve().parent

STATE = (
    Path.home()
    / ".local/state/personal/theme"
)

OUTPUT = STATE / "theme.json"
CONFIG = BASE / "config.json"


def read_json(path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def current_wallpaper():
    output = subprocess.check_output(
        ["awww", "query"],
        text=True
    )

    for line in output.splitlines():
        marker = "currently displaying: image: "

        if marker not in line:
            continue

        path = Path(
            line.split(marker, 1)[1].strip()
        ).expanduser()

        if path.is_file():
            return path.resolve()

    raise RuntimeError(
        "No readable wallpaper detected"
    )


def atomic_write(path, data):
    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=path.parent,
            delete=False
        ) as file:
            temporary = Path(file.name)

            json.dump(
                data,
                file,
                indent=4
            )

            file.write("\n")
            file.flush()

            os.fsync(file.fileno())

        os.replace(temporary, path)

    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def build(path, override=None):
    start = time.perf_counter()

    config = read_json(CONFIG, {})

    if override:
        config["mode"] = override

    previous = read_json(OUTPUT, {})

    settings = config.get(
        "analysis",
        {}
    )

    analysis = analyze(
        path,
        sample_size=settings.get(
            "sampleSize",
            128
        ),
        clusters=settings.get(
            "clusters",
            8
        )
    )

    mode = classify(
        analysis,
        config,
        previous.get("mode")
    )

    palette = generate(
        analysis,
        mode,
        config
    )

    checks = {}

    for key in (
        "foreground",
        "secondary",
        "muted",
        "accent",
        "success",
        "danger",
        "warning"
    ):
        checks[key] = round(
            min(
                contrast(
                    palette[key],
                    palette[surface]
                )
                for surface in (
                    "background",
                    "surface",
                    "elevated",
                    "hover",
                    "pressed"
                )
            ),
            2
        )

    checks["accentForeground"] = round(
        contrast(
            palette["accentForeground"],
            palette["accent"]
        ),
        2
    )

    return {
        "version": 1,
        "wallpaper": str(path),
        "mode": mode,
        "preference": config.get(
            "mode",
            "auto"
        ),
        "generatedAt": int(time.time()),
        "generationMs": round(
            (time.perf_counter() - start)
            * 1000,
            2
        ),
        "analysis": analysis,
        "palette": palette,
        "contrast": checks
    }


def main():
    parser = argparse.ArgumentParser(
        prog="theme-engine"
    )

    parser.add_argument(
        "wallpaper",
        nargs="?"
    )

    parser.add_argument(
        "--mode",
        choices=[
            "auto",
            "light",
            "dark"
        ]
    )

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    args = parser.parse_args()

    path = (
        Path(args.wallpaper)
        .expanduser()
        .resolve()
        if args.wallpaper
        else current_wallpaper()
    )

    result = build(
        path,
        args.mode
    )

    if not args.dry_run:
        atomic_write(
            OUTPUT,
            result
        )

        config = read_json(CONFIG, {})

        from adapters import apply_all
        import sys

        warnings = apply_all(
            result["palette"],
            result["mode"],
            config
        )

        for warning in warnings:
            print(warning, file=sys.stderr)

    print(
        json.dumps(
            result,
            indent=4
        )
    )


if __name__ == "__main__":
    main()