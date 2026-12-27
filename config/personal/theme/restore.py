#!/usr/bin/env python3

import argparse
import json
import subprocess
import time
import sys
from pathlib import Path

from engine import (
    read_json,
    current_wallpaper,
    CONFIG,
    OUTPUT,
    build,
    atomic_write
)

from adapters import apply_all
from adapters.hyprland import apply as apply_borders

HOME = Path.home()

LIBRARY_STATE = (
    HOME
    / ".local/state/personal/wallpapers/library.json"
)


def wait_for_wallpaper_daemon(timeout=20):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        try:
            result = subprocess.run(
                ["awww", "query"],
                capture_output=True,
                text=True,
                timeout=2
            )

            if result.returncode == 0 and result.stdout.strip():
                return True

        except (OSError, subprocess.TimeoutExpired):
            pass

        time.sleep(0.5)

    return False


def restore_borders():
    theme = read_json(OUTPUT, {})
    config = read_json(CONFIG, {})

    if not theme.get("palette"):
        return

    if not config.get(
        "integrations", {}
    ).get("hyprland", True):
        return

    apply_borders(
        theme["palette"],
        theme["mode"]
    )


def restore():
    config = read_json(CONFIG, {})
    theme = read_json(OUTPUT, {})
    library = read_json(LIBRARY_STATE, {})

    if not wait_for_wallpaper_daemon():
        raise RuntimeError("Wallpaper daemon unavailable")

    candidates = [
        library.get("current"),
        theme.get("wallpaper")
    ]

    path = next(
        (
            Path(value)
            for value in candidates
            if value and Path(value).is_file()
        ),
        None
    )

    if path is None:
        path = current_wallpaper()

    try:
        current = current_wallpaper()
    except Exception:
        current = None

    if current != path.resolve():
        subprocess.run(
            [
                "awww",
                "img",
                str(path),
                "--transition-type",
                "none"
            ],
            check=True,
            timeout=30
        )

    preference = config.get("mode", "auto")

    if (
        theme.get("wallpaper") != str(path)
        or not theme.get("palette")
        or theme.get("preference") != preference
    ):
        theme = build(path, preference)
        atomic_write(OUTPUT, theme)

    warnings = apply_all(
        theme["palette"],
        theme["mode"],
        config
    )

    return {
        "wallpaper": str(path),
        "mode": theme["mode"],
        "preference": preference,
        "accent": theme["palette"]["accent"],
        "warnings": warnings
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--borders-only",
        action="store_true"
    )

    args = parser.parse_args()

    if args.borders_only:
        restore_borders()
        return

    print(json.dumps(restore(), indent=4))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)