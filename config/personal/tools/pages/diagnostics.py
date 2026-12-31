"""Diagnostics: checks that find common problems, with what to do about them."""

import json
import os
import platform
import re
import socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psutil

from common import HOME, ToolError, action, attempt, column, read, root, row, run, size, terminal

ACTIONS = {
    "smart": action("Check drive health"),
    "updates": action("Check for updates"),
    "doctor": action("Check dotfiles"),
    "goto": action("Show"),
    "update": action("Update now", "Update the whole system? A terminal opens to show progress."),
}
OK, WARN, BAD = "ok", "warn", "bad"


def failed_services():
    names = [item["unit"] for scope in ([], ["--user"]) for item in
             json.loads(run("systemctl", *scope, "list-units", "--failed", "-o", "json"))]
    return (BAD, ", ".join(names), "Open the service to read its log.", "services:failed") if names \
        else (OK, "None have failed")


def disk_space():
    worst, seen = [], set()
    for part in psutil.disk_partitions():
        if part.device in seen:
            continue
        seen.add(part.device)
        try:
            use = psutil.disk_usage(part.mountpoint)
        except OSError:
            continue
        if use.percent > 85:
            worst.append((use.percent, f"{part.mountpoint} has {size(use.free)} left"))
    if worst:
        return (BAD if max(worst)[0] > 95 else WARN, "; ".join(text for _, text in worst),
                "Run cache-clean, or move large files away.", "resources:disks")
    return OK, f"{size(psutil.disk_usage('/').free)} free on /"


def memory():
    use, swap = psutil.virtual_memory(), psutil.swap_memory()
    pressure = re.search(r"some avg10=\S+ avg60=(\S+)", read("/proc/pressure/memory"))
    waiting = float(pressure[1]) if pressure else 0
    text = f"{size(use.available)} available, {size(swap.used)} in swap"
    if waiting > 10 or use.percent > 92:
        return BAD, text, "Close what you don't need; sort tasks by memory.", "tasks:mine"
    if use.percent > 85 or swap.percent > 70:
        return WARN, text, "Memory is getting full. Restarting big apps helps.", "tasks:mine"
    return OK, text


def heat():
    readings = [(s.current, chip) for chip, sensors in psutil.sensors_temperatures().items()
                for s in sensors if s.current]
    if not readings:
        return OK, "No sensors found"
    top, chip = max(readings)
    return (BAD if top > 97 else WARN, f"{top:.0f}°C ({chip})", "Check that the vents are clear.",
            "resources:heat") if top > 88 else (OK, f"Hottest part is {top:.0f}°C ({chip})")


def errors():
    out = attempt("journalctl", "-b", "-p", "2", "-q", "--no-pager", "-o", "json",
                  "--output-fields=PRIORITY")
    count = len(out.splitlines())
    return (WARN, f"{count} critical messages since you started", "Read them in Events.",
            "events:") if count else (OK, "No critical messages since you started")


def crashes():
    out = attempt("coredumpctl", "list", "--since", "-7d", "--json=short", "-q", default="[]", ok=(0, 1))
    try:
        names = [Path(item.get("exe") or "unknown").name for item in json.loads(out or "[]")]
    except ValueError:
        names = []
    if not names:
        return OK, "No crashes in the last 7 days"
    top = sorted(set(names), key=names.count, reverse=True)[:4]
    return (WARN, f"{len(names)} in the last 7 days: " + ", ".join(f"{n} ({names.count(n)})" for n in top),
            "coredumpctl info NAME shows why.")


def restart():
    return (OK, f"Running {platform.release()}") if Path("/usr/lib/modules", platform.release()).exists() \
        else (WARN, "The kernel was updated", "Restart to use it. New devices may not work until then.")


def config_files():
    found = [os.path.join(folder, name) for folder, _, names in os.walk("/etc")
             for name in names if name.endswith((".pacnew", ".pacsave"))]
    return (WARN, f"{len(found)} waiting: " + ", ".join(found[:3]), "Run pacdiff to merge them.") \
        if found else (OK, "No updated settings files to merge")


def orphans():
    names = attempt("pacman", "-Qdtq").split()
    return (WARN, f"{len(names)} that no other package needs",
            "You may still use some: read pacman -Qdt first.") \
        if len(names) > 10 else (OK, f"{len(names)} unused packages")


def battery():
    for supply in Path("/sys/class/power_supply").glob("BAT*"):
        for kind in ("energy", "charge"):
            full, design = read(supply / f"{kind}_full"), read(supply / f"{kind}_full_design")
            if full.isdigit() and design.isdigit() and int(design):
                health = int(full) / int(design) * 100
                text = f"Holds {health:.0f}% of its original charge"
                return (WARN, text, "Below 60%, a new battery is worth it.") if health < 60 else (OK, text)
    return OK, "No battery"


def network():
    state = attempt("nmcli", "-t", "-f", "STATE,CONNECTIVITY", "general").strip()
    if not state.startswith("connected"):
        return BAD, "Not connected", "Open Wi-Fi from the sidebar."
    try:
        socket.getaddrinfo("archlinux.org", 443)
    except OSError:
        return BAD, "Connected, but names don't resolve", "Check the DNS server or reconnect."
    return OK, "Connected, and names resolve"


def clock():
    synced = attempt("timedatectl", "show", "-p", "NTPSynchronized", "--value").strip()
    return (OK, "Set from the internet") if synced == "yes" else \
        (WARN, "Not set from the internet", "Run: timedatectl set-ntp true")


def drivers():
    from pages import devices
    names = [r["cells"]["name"] for r in devices.load({})["rows"] if "problem" in r["tags"]]
    return (WARN, ", ".join(names), "Some hardware may not work.", "devices:problem") if names \
        else (OK, "Every device has what it needs")


def hyprland():
    text = attempt("hyprctl", "configerrors").strip()
    return (WARN, text[:200], "Fix the config, then run dots reload.") if text else (OK, "No config errors")


CHECKS = [("Services", failed_services), ("Disk space", disk_space), ("Memory", memory),
          ("Temperature", heat), ("Critical messages", errors), ("Crashes", crashes),
          ("Restart needed", restart), ("Settings files", config_files), ("Unused packages", orphans),
          ("Battery", battery), ("Network", network), ("Clock", clock), ("Drivers", drivers),
          ("Hyprland", hyprland)]


def load(options):
    def check(item):
        name, function = item
        try:
            tone, result, *more = function()
        except Exception as error:
            tone, result, more = WARN, f"Could not check: {error}", []
        advice, target = (more + ["", ""])[:2]
        return row(name, {"name": name, "result": result, "advice": advice,
                          "state": {OK: "Good", WARN: "Look", BAD: "Problem"}[tone]},
                   {"state": {BAD: 0, WARN: 1, OK: 2}[tone]}, tone,
                   [] if tone == OK else ["problem"], ["goto"] if target else [], {"goto": target})

    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(check, CHECKS))
    problems = sum(r["tone"] != OK for r in rows)
    return {
        "columns": [column("state", "", 80), column("name", "Check", 150),
                    column("result", "Result"), column("advice", "What to do", 280)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["smart", "updates", "doctor"],
        "order": ["state", False], "filters": [["", "All"], ["problem", "Problems"]],
        "summary": f"{problems} to look at" if problems else "Everything looks good",
    }


def detail(id):
    return {"lines": []}


def act(name, id, form):
    if name == "smart":
        drives = [f"/dev/{d.name}" for d in Path("/sys/block").iterdir()
                  if re.fullmatch(r"nvme\d+n\d+|sd[a-z]+", d.name)]
        if not drives:
            raise ToolError("No drives to check")
        # One command, so there is one password prompt. smartctl's status is a set of flags.
        text = root("sh", "-c", 'for d; do echo "== $d"; smartctl -H -A "$d"; echo; done; exit 0',
                    "sh", *sorted(drives))
        return {"message": "Drives checked", "title": "Drive health", "output": text}
    if name == "updates":
        text = run("checkupdates", "--nocolor", timeout=120, ok=(0, 2)).strip()
        count = len(text.splitlines())
        return {"message": f"{count} updates" if count else "Up to date", "title": f"{count} updates",
                "output": text, "next": "update" if count else ""}
    if name == "update":
        terminal("Update", "sudo", "pacman", "-Syu")
        return "Continue in the terminal"
    if name == "doctor":
        text = run(str(HOME / ".local/bin/dots"), "doctor", timeout=60, ok=(0, 1))
        return {"message": "Checked", "title": "Dotfiles",
                "output": re.sub(r"\x1b\[[\d;]*m", "", text)}
    raise ToolError("Unknown action")
