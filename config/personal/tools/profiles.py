"""Window profiles: which programs are open where, saved and brought back."""

import json
import os
import shlex
import shutil
import time
from configparser import ConfigParser, Error
from pathlib import Path

from common import HOME, STATE, ToolError, checkpoint, launch, slug
from hypr import dispatch, windows

FOLDER = STATE / "profiles"
SKIP = ("personal-", "ambient-", "xdg-desktop-portal", "org.quickshell", "zenity")
WAIT = 20


def saved():
    found = {}
    for path in sorted(FOLDER.glob("*.json")):
        try:
            data = json.loads(path.read_text())
            found[data["name"]] = data
        except (OSError, ValueError, KeyError):
            continue
    return found


def store(data):
    FOLDER.mkdir(parents=True, exist_ok=True)
    path = FOLDER / f"{slug(data['name'])}.json"
    path.write_text(json.dumps(data, indent=2))


def entries():
    """Window class -> how its menu entry starts it."""
    found = {}
    bases = [Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share"),
             *map(Path, (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"))]
    for base in bases:
        for path in sorted((base / "applications").glob("*.desktop")):
            entry = ConfigParser(interpolation=None, strict=False)
            try:
                entry.read(path)
                main = entry["Desktop Entry"]
            except (Error, KeyError, UnicodeDecodeError, OSError):
                continue
            for name in filter(None, (main.get("StartupWMClass"), path.stem)):
                found.setdefault(name.lower(), path.stem)
    return found


def how(client, menu):
    """The command that opens a program again."""
    if (name := client["class"].lower()) in menu:
        return ["gtk-launch", menu[name]]
    try:
        parts = Path(f"/proc/{client['pid']}/cmdline").read_bytes().decode().rstrip("\0").split("\0")
    except (OSError, UnicodeDecodeError):
        return []
    return parts if parts and shutil.which(parts[0]) else []


def usable(w):
    return not w["class"].startswith(SKIP)


def capture(name):
    menu = entries()
    items = [{"app": w["class"], "command": how(w, menu), "workspace": w["workspace"]["name"], "floating": w["floating"],
              "pinned": w["pinned"], "at": w["at"], "size": w["size"]}
             for w in sorted(windows(), key=lambda w: (w["workspace"]["id"] or 0, w["at"])) if usable(w)]
    if not items:
        raise ToolError("No windows are open")
    store({"name": name, "at": time.time(), "windows": items})
    return len(items)


def space(name):
    return name if name.startswith("special") or name.lstrip("-").isdigit() else f"name:{name}"


def settle(item, address):
    target = f"address:{address}"
    dispatch("window.move", workspace=space(item["workspace"]), follow=False, window=target)
    dispatch("window.float", action="on" if item["floating"] else "off", window=target)
    if item["floating"]:
        dispatch("window.resize", x=item["size"][0], y=item["size"][1], window=target)
        dispatch("window.move", x=item["at"][0], y=item["at"][1], window=target)
        dispatch("window.pin", action="on" if item["pinned"] else "off", window=target)


def restore(name):
    """Move windows that are open, and start programs that are not."""
    profile = saved().get(name)
    if not profile:
        raise ToolError(f"There is no profile called {name}")
    waiting, taken = [], set()
    for item in profile["windows"]:
        match = next((w for w in windows() if w["class"] == item["app"] and w["address"] not in taken), None)
        if match:
            taken.add(match["address"])
            settle(item, match["address"])
        else:
            waiting.append(item)
    for item in waiting:
        if item["command"]:
            launch(*item["command"])
    missing = [item for item in waiting if not item["command"]]
    waiting = [item for item in waiting if item["command"]]
    end = time.monotonic() + WAIT
    while waiting and time.monotonic() < end:
        checkpoint("Waiting for " + ", ".join(sorted({item["app"] for item in waiting})))
        time.sleep(0.3)
        for w in windows():
            item = next((i for i in waiting if i["app"] == w["class"]), None)
            if item and w["address"] not in taken:
                taken.add(w["address"])
                waiting.remove(item)
                settle(item, w["address"])
    late = sorted({item["app"] for item in waiting + missing})
    return f"Restored, except {', '.join(late)}" if late else f"Restored {len(profile['windows'])} windows"
