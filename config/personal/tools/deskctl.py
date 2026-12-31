#!/usr/bin/env python3
"""Desktop tools from the keyboard, and what the overlay asks for.

Usage: deskctl.py zones | zoom in|out|off | profile NAME
"""

import json
import os
import signal
import subprocess
import sys
import time

from common import ToolError


def pointer():
    """Print the pointer's position while it moves, until the reader goes away."""
    import socket
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    path = f"{os.environ['XDG_RUNTIME_DIR']}/hypr/{os.environ['HYPRLAND_INSTANCE_SIGNATURE']}/.socket.sock"
    last = None
    while True:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as link:
            link.connect(path)
            link.sendall(b"cursorpos")
            now = link.recv(64).decode()
        if now != last:
            print(now.replace(",", " "), flush=True)
            last = now
        elif os.getppid() == 1:
            return
        time.sleep(1 / 60)


def main(args):
    command, *rest = args or [""]
    if command == "pointer":
        pointer()
    elif command == "zones":
        from zones import picker
        picker()
    elif command == "place":
        from zones import place
        place(rest[0], int(rest[1]))
    elif command == "arrange":
        from zones import arrange
        arrange()
    elif command == "save-zones":
        from hypr import edit_state
        from zones import BUILT_IN, valid
        name, zones = rest[0], valid(json.loads(rest[1]))
        if name in BUILT_IN:
            raise ToolError("Built-in layouts can't be changed")

        def change(state):
            state["zones"]["layouts"][name] = zones
            state["zones"]["current"] = name
        edit_state(change, apply=False)
    elif command == "zoom" and rest and rest[0] in ("in", "out", "off"):
        from pages.screentools import set_zoom
        set_zoom(rest[0])
    elif command == "profile" and rest:
        from profiles import restore
        subprocess.run(["notify-send", "-a", "Desktop tools", rest[0], restore(rest[0])], check=False)
    else:
        raise ToolError(__doc__.strip())


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ToolError as error:
        subprocess.run(["notify-send", "-a", "Desktop tools", "Desktop tools", str(error)], check=False)
        sys.exit(str(error))
