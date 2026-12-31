"""Network monitor: live speed, and which programs use it."""

import re
import threading
import time
from collections import deque
from pathlib import Path

from common import action, attempt, column, read, row, run, size
from netinfo import USERS, default_route, is_local, split_address

lock = threading.Lock()
last = {"at": 0, "sockets": {}, "device": {}}
totals, history = {}, {}


def sockets():
    """Socket -> (program, pid, other end, sent, received) for connections that leave this computer."""
    found = {}
    for line in run("ss", "-tniOpH", "state", "established").splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue
        host, port = split_address(parts[3])
        if is_local(host):
            continue
        user = USERS.search(line)
        sent, got = (re.search(rf"\b{key}:(\d+)", line) for key in ("bytes_sent", "bytes_received"))
        found[parts[2], parts[3]] = (user[1] if user else "System", int(user[2]) if user else 0, f"{host}:{port}",
                                     int(sent[1]) if sent else 0, int(got[1]) if got else 0)
    return found


def graph(name, value, detail, amount, top=None):
    points = history.setdefault(name, deque(maxlen=60))
    points.append(round(amount, 1))
    return {"name": name, "value": value, "detail": detail, "history": list(points), "top": top or max(max(points), 1)}


def load(opts):
    with lock:
        device, router = default_route()
        now, current = time.monotonic(), sockets()
        gap = now - last["at"]
        fresh = not last["at"] or gap > 15  # The page was closed for a while.
        apps = {}
        for key, (name, pid, _, sent, got) in current.items():
            before = last["sockets"].get(key)
            up = max(0, sent - before[3]) if before else 0 if fresh else sent
            down = max(0, got - before[4]) if before else 0 if fresh else got
            app, total = apps.setdefault(name, [0, 0, 0]), totals.setdefault(name, [0, 0])
            app[0], app[1], app[2] = app[0] + down, app[1] + up, app[2] + 1
            total[0], total[1] = total[0] + down, total[1] + up
        base = f"/sys/class/net/{device}/statistics"
        counts = [int(read(f"{base}/{way}_bytes", "0") or 0) for way in ("rx", "tx")]
        old = last["device"].get(device, counts)
        down, up = (0, 0) if fresh else (max(0, a - b) / gap for a, b in zip(counts, old))
        last.update(at=now, sockets=current, device={device: counts})
    cards = [graph("Download", f"{size(down)}/s", f"{size(counts[0])} since start", down),
             graph("Upload", f"{size(up)}/s", f"{size(counts[1])} since start", up)]
    if router:
        reply = re.search(r"time=([\d.]+)", attempt("ping", "-n", "-c", "1", "-W", "1", router, timeout=3))
        delay = float(reply[1]) if reply else 0
        cards.append(graph("Router delay", f"{delay:.0f} ms" if reply else "No reply", "Under 10 ms is good", delay))
    if Path(f"/sys/class/net/{device}/wireless").exists():
        link = attempt("iw", "dev", device, "link")
        signal, speed = re.search(r"signal: (-\d+)", link), re.search(r"tx bitrate: ([\d.]+)", link)
        if signal:
            strength = max(0, min(100, 2 * (int(signal[1]) + 100)))
            cards.append(graph("Wi-Fi signal", f"{strength}%",
                               f"Link speed {float(speed[1]):.0f} Mbit/s" if speed else "", strength, 100))
    rows = []
    for name, (got, sent, count) in apps.items():
        all_down, all_up = totals[name]
        rate = 0 if fresh else (got + sent) / gap
        rows.append(row(
            name, {"name": name, "down": "" if fresh else f"{size(got / gap)}/s", "up": "" if fresh else f"{size(sent / gap)}/s",
                   "total": size(all_down + all_up), "count": str(count)},
            {"down": 0 if fresh else got / gap, "up": 0 if fresh else sent / gap, "total": all_down + all_up, "count": count},
            "ok" if rate > 1024 else "", [], ["ports"]))
    return {
        "cards": cards, "rows": rows, "refresh": 2000, "order": ["total", True], "filters": [],
        "columns": [column("name", "Program"), column("down", "Download", 110, right=True),
                    column("up", "Upload", 110, right=True), column("total", "Since opened", 120, right=True),
                    column("count", "Connections", 100, right=True)],
        "actions": {"ports": action("See connections")}, "activate": ["ports"],
        "summary": f"On {device}. Programs show TCP only; some video and calls use UDP" if device else "Not connected",
        "empty": "No program is using the network",
    }


def detail(id):
    ends = sorted({end for name, _, end, *_ in sockets().values() if name == id})
    return {"lines": [["Connected to", f"{len(ends)} addresses"]], "text": "\n".join(ends)}


def act(name, id, form):
    return {"open": {"page": "ports", "options": {"program": id}}}
