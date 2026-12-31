#!/usr/bin/env python3
"""Answers the system tools window: one JSON request and one JSON answer per line.

Try a page by hand:  server.py PAGE
"""

import importlib
import json
import os
import signal
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

from common import HOME, ToolError, job

PAGES = ("tasks", "resources", "devices", "services", "startup", "events",
         "sysinfo", "kernels", "diagnostics", "environment", "accounts", "schedule",
         "usage", "partitions", "duplicates", "rename", "locks", "integrity",
         "health", "backup", "erase", "cleanup", "permissions", "compare",
         "traffic", "connections", "ports", "dns", "speed", "firewall",
         "vpn", "bandwidth", "lan", "hosts",
         "config", "winrules", "layouts", "shortcuts", "remap", "mouse", "screens",
         "ontop", "screentools", "profiles", "assign", "opacity",
         "mixer", "audio", "microphone", "equalizer", "graph", "brightness",
         "nightlight", "colour", "recorder")

output = threading.Lock()
stops = {}
acting = set()


def browse(request):
    """Let the person pick a folder or file; empty when they cancel."""
    kind = [] if request.get("file") else ["--directory"]
    done = subprocess.run(["zenity", "--file-selection", *kind, f"--filename={HOME}/"],
                          capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return {"path": done.stdout.rstrip("\n")}


def answer(request):
    if request.get("kind") == "browse":
        return browse(request)
    page = request.get("page")
    if page not in PAGES:
        raise ToolError("Unknown page")
    module = importlib.import_module(f"pages.{page}")
    kind = request.get("kind")
    if kind == "load":
        return module.load(request.get("options") or {})
    if kind == "detail":
        return module.detail(request["row"])
    if kind == "act":
        result = module.act(request["action"], request.get("row", ""), request.get("form") or {})
        return result if isinstance(result, dict) else {"message": result or "Done"}
    raise ToolError("Unknown request")


def send(reply):
    with output:
        try:
            print(json.dumps(reply), flush=True)
        except BrokenPipeError:
            pass


def handle(request, stop):
    id = request.get("id")
    reply = {"id": id}
    job.stop, job.options = stop, request.get("options")
    job.say = lambda text: send({"id": id, "progress": text})
    try:
        reply["data"] = answer(request)
    except ToolError as error:
        reply["error"] = str(error)
    except Exception as error:
        traceback.print_exc()
        reply["error"] = f"{type(error).__name__}: {error}"
    stops.pop(id, None)
    send(reply)
    acting.discard(id)


def main():
    if len(sys.argv) > 1:
        print(json.dumps(answer({"page": sys.argv[1], "kind": "load"}), indent=1))
        return
    # Password prompts can wait a long time, so requests don't queue behind them.
    pool = ThreadPoolExecutor(8)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    for line in sys.stdin:
        request = json.loads(line)
        if request.get("kind") == "cancel":
            if stop := stops.get(request.get("target")):
                stop.set()
            continue
        id = request.get("id")
        stop = stops[id] = threading.Event()
        if request.get("kind") == "act":
            acting.add(id)
        pool.submit(handle, request, stop)
    # The window closed. Changes to files are finished; looking around is not.
    while acting:
        time.sleep(0.1)
    os._exit(0)


if __name__ == "__main__":
    main()
