#!/usr/bin/env python3
"""Adds up network use per day and network. Run every few minutes by personal-traffic.timer."""

import fcntl
import json
import subprocess
import time
from pathlib import Path

from common import STATE, attempt, read, size
from netinfo import physical

LOG = STATE / "traffic.json"


def book():
    try:
        return json.loads(LOG.read_text())
    except (OSError, ValueError):
        return {"days": {}, "last": {}, "limit": 0, "warned": ""}


def store(data):
    temporary = LOG.with_suffix(".new")
    temporary.write_text(json.dumps(data))
    temporary.replace(LOG)


def locked():
    """Held while the log changes: the timer and the window can both do so."""
    LOG.parent.mkdir(parents=True, exist_ok=True)
    handle = open(LOG.with_suffix(".lock"), "w")
    fcntl.flock(handle, fcntl.LOCK_EX)
    return handle


def month_total(data, month):
    return sum(sum(used) for day, nets in data["days"].items() if day.startswith(month) for used in nets.values())


def add(data, counters, boot, today):
    """Add what each device moved since last time. counters: device -> (network, received, sent)."""
    for device, (network, got, sent) in counters.items():
        before = data["last"].get(device)
        if before and before[0] == boot and got >= before[1] and sent >= before[2]:
            got_new, sent_new = got - before[1], sent - before[2]
        else:  # The first look, or the counters restarted from zero with the computer.
            got_new, sent_new = (got, sent) if before else (0, 0)
        if got_new or sent_new:
            total = data["days"].setdefault(today, {}).setdefault(network or device, [0, 0])
            total[0], total[1] = total[0] + got_new, total[1] + sent_new
        data["last"][device] = [boot, got, sent]


def record():
    with locked():
        data, counters = book(), {}
        for path in Path("/sys/class/net").iterdir():
            if physical(path.name):
                name = attempt("nmcli", "-g", "GENERAL.CONNECTION", "device", "show", path.name).strip()
                counters[path.name] = (name, *(int(read(path / f"statistics/{way}_bytes", "0") or 0) for way in ("rx", "tx")))
        add(data, counters, read("/proc/sys/kernel/random/boot_id"), time.strftime("%Y-%m-%d"))
        month = time.strftime("%Y-%m")
        over = data["limit"] and month_total(data, month) > data["limit"] and data["warned"] != month
        if over:
            data["warned"] = month
        store(data)
    if over:
        subprocess.run(["notify-send", "-u", "critical", "Monthly data limit reached",
                        f"{size(data['limit'])} used this month"], check=False)


if __name__ == "__main__":
    record()
