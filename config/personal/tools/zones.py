"""Zones: named parts of the screen that windows can be put in."""

import json

from common import HOME, ToolError, launch
from hypr import ctl, dispatch, load_state, window

# Each zone is x, y, width and height as parts of the screen.
BUILT_IN = {
    "Halves": [[0, 0, 1 / 2, 1], [1 / 2, 0, 1 / 2, 1]],
    "Thirds": [[0, 0, 1 / 3, 1], [1 / 3, 0, 1 / 3, 1], [2 / 3, 0, 1 / 3, 1]],
    "Wide middle": [[0, 0, 1 / 4, 1], [1 / 4, 0, 1 / 2, 1], [3 / 4, 0, 1 / 4, 1]],
    "Main and two": [[0, 0, 2 / 3, 1], [2 / 3, 0, 1 / 3, 1 / 2], [2 / 3, 1 / 2, 1 / 3, 1 / 2]],
    "Quarters": [[0, 0, 1 / 2, 1 / 2], [1 / 2, 0, 1 / 2, 1 / 2], [0, 1 / 2, 1 / 2, 1 / 2], [1 / 2, 1 / 2, 1 / 2, 1 / 2]],
}


def layouts(state=None):
    return {**BUILT_IN, **(state or load_state())["zones"]["layouts"]}


def current(state=None):
    state = state or load_state()
    name = state["zones"]["current"]
    return name if name in layouts(state) else "Halves"


def valid(zones):
    if not isinstance(zones, list) or not 1 <= len(zones) <= 20:
        raise ToolError("A layout has 1 to 20 zones")
    for zone in zones:
        if len(zone) != 4 or not all(isinstance(n, (int, float)) and -0.001 <= n <= 1.001 for n in zone) \
                or zone[2] < 0.04 or zone[3] < 0.04 or zone[0] + zone[2] > 1.001 or zone[1] + zone[3] > 1.001:
            raise ToolError("A zone is too small or off the screen")
    return [[round(n, 4) for n in zone] for zone in zones]


def area(monitor):
    """The part of a monitor that the bar leaves free, in layout coordinates."""
    width, height = monitor["width"] / monitor["scale"], monitor["height"] / monitor["scale"]
    if monitor["transform"] % 2:
        width, height = height, width
    left, top, right, bottom = monitor["reserved"]
    return monitor["x"] + left, monitor["y"] + top, width - left - right, height - top - bottom


def gaps():
    found = {o["name"]: str(o["current"]).split() for o in ctl("descriptions") if o["name"] in ("general:gaps_in", "general:gaps_out")}
    return int(found["general:gaps_in"][0]), int(found["general:gaps_out"][0])


def put(address, zone, monitor):
    """Float a window into a zone, with the same gaps as tiled windows."""
    x, y, width, height = area(monitor)
    inner, outer = gaps()
    left, top, right, bottom = zone[0], zone[1], zone[0] + zone[2], zone[1] + zone[3]
    x1 = x + left * width + (outer if left < 0.001 else inner)
    y1 = y + top * height + (outer if top < 0.001 else inner)
    x2 = x + right * width - (outer if right > 0.999 else inner)
    y2 = y + bottom * height - (outer if bottom > 0.999 else inner)
    target = f"address:{address}"
    if window(address)["fullscreen"]:
        dispatch("window.fullscreen_state", internal=0, client=0, window=target)
    dispatch("window.float", action="on", window=target)
    dispatch("window.resize", x=round(x2 - x1), y=round(y2 - y1), window=target)
    dispatch("window.move", x=round(x1), y=round(y1), window=target)


def monitor_of(client):
    return next(m for m in ctl("monitors") if m["id"] == client["monitor"])


def place(address, number):
    zones = layouts()[current()]
    if not 1 <= number <= len(zones):
        raise ToolError("There is no such zone")
    put(address, zones[number - 1], monitor_of(window(address)))


def arrange():
    """Put the windows of this workspace into the zones, most recently used first."""
    space = ctl("activeworkspace")["id"]
    zones = layouts()[current()]
    found = sorted((w for w in ctl("clients") if w["mapped"] and w["class"] and w["workspace"]["id"] == space and not w["pinned"]),
                   key=lambda w: w["focusHistoryID"])
    for client, zone in zip(found, zones):
        put(client["address"], zone, monitor_of(client))
    return min(len(found), len(zones))


def overlay(mode, **extra):
    """Show the zone picker or the designer on the monitor in use."""
    monitor = next(m for m in ctl("monitors") if m["focused"])
    x, y, width, height = area(monitor)
    data = {"screen": monitor["name"], "area": [x - monitor["x"], y - monitor["y"], width, height], **extra}
    launch(str(HOME / ".config/personal/scripts/overlay"), mode, json.dumps(data))


def picker():
    active = ctl("activewindow")
    if not active.get("address"):
        raise ToolError("Select a window first")
    name = current()
    overlay("zones", address=active["address"], title=active["title"] or active["class"], name=name, zones=layouts()[name])


def designer(name):
    overlay("design", name=name, zones=layouts().get(name, []))
