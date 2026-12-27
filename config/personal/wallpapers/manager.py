#!/usr/bin/env python3

import argparse
import hashlib
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageOps

HOME = Path.home()
BASE = HOME / ".config/personal"

sys.path.insert(0, str(BASE / "theme"))

from engine import (
    build,
    atomic_write,
    read_json,
    current_wallpaper,
    CONFIG,
    OUTPUT
)

from adapters import apply_all

LIBRARY = HOME / "Pictures/Wallpapers"

CACHE = HOME / ".cache/personal/wallpapers"
THUMBNAILS = CACHE / "thumbnails"
PALETTES = CACHE / "palettes"

STATE = HOME / ".local/state/personal/wallpapers"
STATE_FILE = STATE / "library.json"

EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".gif"
}

SOURCES = [
    LIBRARY,
    HOME / ".local/share/wallpapers"
]

TRANSITIONS = [
    "none",
    "fade",
    "grow",
    "wipe",
    "wave",
    "outer",
    "random"
]


def prepare():
    for directory in (
        LIBRARY,
        THUMBNAILS,
        PALETTES,
        STATE
    ):
        directory.mkdir(
            parents=True,
            exist_ok=True
        )


def state():
    return read_json(
        STATE_FILE,
        {
            "favourites": [],
            "recent": [],
            "current": None,
            "transition": "fade"
        }
    )


def save_state(data):
    atomic_write(STATE_FILE, data)


def image_path(path):
    path = Path(path).expanduser().resolve()

    if not path.is_file():
        raise FileNotFoundError(path)

    if path.suffix.lower() not in EXTENSIONS:
        raise ValueError("Unsupported image format")

    return path


def fingerprint(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        while chunk := file.read(1024 * 1024):
            digest.update(chunk)

    return digest.hexdigest()


def discover():
    images = {}

    for source in SOURCES:
        if not source.exists():
            continue

        for path in source.rglob("*"):
            if not path.is_file():
                continue

            if path.suffix.lower() not in EXTENSIONS:
                continue

            if source == SOURCES[1]:
                relative = path.relative_to(source)

                if not any(
                    part.lower() in (
                        "wallpaper",
                        "wallpapers"
                    )
                    for part in relative.parts[:-1]
                ):
                    continue

            resolved = path.resolve()

            images[str(resolved)] = resolved

    return sorted(
        images.values(),
        key=lambda path: (
            path.stem.lower(),
            str(path).lower()
        )
    )


def thumbnail(path):
    key = fingerprint(path)

    target = THUMBNAILS / f"{key}.jpg"

    if target.exists():
        return target

    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)

        image = ImageOps.fit(
            image.convert("RGB"),
            (480, 270),
            method=Image.Resampling.LANCZOS
        )

        temporary = target.with_suffix(".tmp")

        image.save(
            temporary,
            format="JPEG",
            quality=86,
            optimize=True
        )

        temporary.replace(target)

    return target


def thumbnail_lookup(path):
    info = path.stat()

    signature = (
        str(path.resolve()),
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns
    )

    key = hashlib.sha256(
        repr(signature).encode()
    ).hexdigest()

    return THUMBNAILS / f"lookup-{key}.jpg"


def cached_thumbnail(path):
    target = thumbnail_lookup(path)

    return str(target) if target.is_file() else ""


def prepare_thumbnail(path):
    import os

    path = image_path(path)
    target = thumbnail_lookup(path)

    if target.is_file():
        return str(target)

    original = thumbnail(path)

    if thumbnail_lookup(path) != target:
        raise RuntimeError("Wallpaper changed during thumbnail generation")

    try:
        os.link(original, target)
    except FileExistsError:
        pass

    return str(target)


def thumbnail_batch(paths):
    result = {}

    for path in dict.fromkeys(paths):
        try:
            result[path] = prepare_thumbnail(path)
        except Exception:
            result[path] = ""

    return result


def palette_key(path, mode):
    config = read_json(CONFIG, {})
    previous = read_json(OUTPUT, {})

    engine_signature = {}

    for name in (
        "colors.py",
        "extractor.py",
        "classifier.py",
        "palette.py",
        "engine.py"
    ):
        engine_signature[name] = fingerprint(
            BASE / "theme" / name
        )

    payload = {
        "image": fingerprint(path),
        "mode": mode,
        "config": config,
        "previousMode": previous.get("mode"),
        "engine": engine_signature
    }

    return hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True
        ).encode()
    ).hexdigest()


def preview(path, mode=None):
    path = image_path(path)

    key = palette_key(path, mode)

    target = PALETTES / f"{key}.json"

    cached = read_json(target, None)

    if cached:
        cached["wallpaper"] = str(path)

        if "analysis" in cached:
            cached["analysis"]["wallpaper"] = str(path)

        cached["cached"] = True

        return cached

    result = build(path, mode)

    atomic_write(target, result)

    result["cached"] = False

    return result


def list_wallpapers(
    query="",
    favourites_only=False,
    include_thumbnails=False,
    include_cached=False
):
    data = state()

    favourites = set(
        data.get("favourites", [])
    )

    try:
        current = str(current_wallpaper())
    except Exception:
        current = data.get("current")

    result = []

    for path in discover():
        absolute = str(path)

        if query.lower() not in absolute.lower():
            continue

        favourite = absolute in favourites

        if favourites_only and not favourite:
            continue

        entry = {
            "name": path.stem,
            "path": absolute,
            "favourite": favourite,
            "current": absolute == current
        }

        if include_cached:
            try:
                entry["thumbnail"] = cached_thumbnail(path)
            except OSError:
                entry["thumbnail"] = ""

        elif include_thumbnails:
            try:
                entry["thumbnail"] = str(
                    thumbnail(path)
                )
            except (OSError, ValueError):
                entry["thumbnail"] = ""

        result.append(entry)

    return result


def apply_wallpaper(
    path,
    mode=None,
    transition=None
):
    path = image_path(path)

    data = state()

    transition = transition or data.get(
        "transition",
        "fade"
    )

    if transition not in TRANSITIONS:
        raise ValueError("Invalid transition")

    theme = preview(path, mode)

    subprocess.run(
        [
            "awww",
            "img",
            str(path),
            "--transition-type",
            transition,
            "--transition-duration",
            "0.8",
            "--transition-fps",
            "60"
        ],
        check=True,
        timeout=30
    )

    theme.pop("cached", None)

    atomic_write(OUTPUT, theme)

    config = read_json(CONFIG, {})

    if mode is not None:
        config["mode"] = mode
        atomic_write(CONFIG, config)

    warnings = apply_all(
        theme["palette"],
        theme["mode"],
        config
    )

    absolute = str(path)

    data["current"] = absolute
    data["transition"] = transition

    data["recent"] = [
        absolute,
        *[
            item
            for item in data.get("recent", [])
            if item != absolute
        ]
    ][:30]

    save_state(data)

    return {
        "wallpaper": absolute,
        "mode": theme["mode"],
        "accent": theme["palette"]["accent"],
        "transition": transition,
        "warnings": warnings
    }


def import_wallpaper(path):
    path = image_path(path)

    with Image.open(path) as image:
        image.verify()

    target = LIBRARY / path.name

    if path == target.resolve():
        return target

    if target.exists():
        if fingerprint(path) == fingerprint(target):
            return target

        index = 1

        while target.exists():
            target = LIBRARY / (
                f"{path.stem}-{index}{path.suffix}"
            )

            index += 1

    shutil.copy2(path, target)

    return target


def toggle_favourite(path):
    path = str(image_path(path))

    data = state()

    favourites = data.get(
        "favourites",
        []
    )

    if path in favourites:
        favourites.remove(path)
        enabled = False
    else:
        favourites.append(path)
        enabled = True

    data["favourites"] = favourites

    save_state(data)

    return {
        "wallpaper": path,
        "favourite": enabled
    }


def status():
    theme = read_json(OUTPUT, {})
    config = read_json(CONFIG, {})
    data = state()

    try:
        current = str(current_wallpaper())
    except Exception:
        current = data.get("current")

    return {
        "wallpaper": current,
        "mode": theme.get("mode", "dark"),
        "preference": config.get("mode", "auto"),
        "transition": data.get("transition", "fade"),
        "accent": theme.get(
            "palette",
            {}
        ).get("accent"),
        "wallpapers": len(discover()),
        "favourites": len(
            data.get("favourites", [])
        ),
        "recent": data.get("recent", [])
    }


def clear_cache():
    for directory in (
        THUMBNAILS,
        PALETTES
    ):
        for path in directory.iterdir():
            if path.is_file():
                path.unlink()

    return {"cleared": True}


def main():
    prepare()

    parser = argparse.ArgumentParser(
        prog="wallpaper"
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    listing = commands.add_parser("list")
    listing.add_argument("--search", default="")
    listing.add_argument("--favourites", action="store_true")
    listing.add_argument("--thumbnails", action="store_true")

    for name in ("preview", "set"):
        command = commands.add_parser(name)
        command.add_argument("path")
        command.add_argument(
            "--mode",
            choices=["auto", "light", "dark"]
        )

        if name == "set":
            command.add_argument(
                "--transition",
                choices=TRANSITIONS
            )

    random_command = commands.add_parser("random")
    random_command.add_argument(
        "--mode",
        choices=["auto", "light", "dark"]
    )
    random_command.add_argument(
        "--transition",
        choices=TRANSITIONS
    )

    importing = commands.add_parser("import")
    importing.add_argument("path")

    favourite = commands.add_parser("favourite")
    favourite.add_argument("path")

    thumb = commands.add_parser("thumbnail")
    thumb.add_argument("path")

    commands.add_parser("library")

    batch = commands.add_parser("thumbnail-batch")
    batch.add_argument("paths", nargs="+")

    commands.add_parser("status")
    commands.add_parser("clear-cache")

    args = parser.parse_args()

    if args.command == "list":
        result = list_wallpapers(
            args.search,
            args.favourites,
            args.thumbnails
        )

    elif args.command == "library":
        result = {
            "settings": status(),
            "wallpapers": list_wallpapers(
                include_cached=True
            )
        }

    elif args.command == "thumbnail-batch":
        result = thumbnail_batch(args.paths)

    elif args.command == "preview":
        result = preview(
            args.path,
            args.mode
        )

    elif args.command == "set":
        result = apply_wallpaper(
            args.path,
            args.mode,
            args.transition
        )

    elif args.command == "random":
        images = discover()

        if not images:
            raise RuntimeError(
                "Wallpaper library is empty"
            )

        try:
            current = current_wallpaper()
        except Exception:
            current = None

        alternatives = [
            path for path in images
            if path != current
        ]

        result = apply_wallpaper(
            random.choice(alternatives or images),
            args.mode,
            args.transition
        )

    elif args.command == "import":
        result = {
            "path": str(
                import_wallpaper(args.path)
            )
        }

    elif args.command == "favourite":
        result = toggle_favourite(args.path)

    elif args.command == "thumbnail":
        result = {
            "thumbnail": str(
                thumbnail(
                    image_path(args.path)
                )
            )
        }

    elif args.command == "status":
        result = status()

    elif args.command == "clear-cache":
        result = clear_cache()

    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)