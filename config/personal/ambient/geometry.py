#!/usr/bin/env python3
"""Tile geometry from DESIGN.md, in logical px for a Hyprland monitor."""

import json
import math
import subprocess
import sys

GAP = 14
RADIUS = 14
RIGHT_COLUMN = 460
CLOCK_HEIGHT = 250
BOTTOM_ROW = 314
TERMINAL_WIDTH = 640


def at(value):
    return math.floor(value + 0.5)


def logical_size(monitor):
    width = round(monitor["width"] / monitor["scale"])
    height = round(monitor["height"] / monitor["scale"])

    if monitor.get("transform", 0) in (1, 3, 5, 7):
        width, height = height, width

    return width, height


def unit(monitor):
    """Logical px per design px."""
    width, height = logical_size(monitor)

    return min(1, width / 1920, height / 1080)


def tiles(monitor):
    """{name: (x, y, width, height)}"""
    width, height = logical_size(monitor)
    u = unit(monitor)
    gap = GAP * u

    left = monitor.get("reserved", [40, 0, 0, 0])[0] + gap
    right = width - gap
    bottom = height - gap

    column = right - RIGHT_COLUMN * u
    row = bottom - BOTTOM_ROW * u
    split = left + TERMINAL_WIDTH * u
    clock = gap + CLOCK_HEIGHT * u

    edges = {
        "github": (left, gap, column - gap, row - gap),
        "terminal": (left, row, split, bottom),
        "session": (split + gap, row, column - gap, bottom),
        "clock": (column, gap, right, clock),
        "spotify": (column, clock + gap, right, bottom)
    }

    result = {}

    for name, (x1, y1, x2, y2) in edges.items():
        x, y = monitor["x"] + at(x1), monitor["y"] + at(y1)
        w, h = at(x2) - at(x1), at(y2) - at(y1)

        result[name] = (x, y, w, h)

    return result


def rounding(monitor):
    return at(RADIUS * unit(monitor))


def monitors():
    return json.loads(subprocess.check_output(
        ["hyprctl", "-j", "monitors"], text=True, timeout=5
    ))


if __name__ == "__main__":
    monitor = next(
        (m for m in monitors() if m.get("focused")), monitors()[0]
    )

    if sys.argv[1:] == ["unit"]:
        print(unit(monitor))
    else:
        print(json.dumps(tiles(monitor), indent=2))
