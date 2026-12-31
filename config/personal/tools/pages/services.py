"""Service manager: system services and your own."""

import json
import re

from common import ToolError, action, attempt, column, row, run, size

ACTIONS = {
    "start": action("Start"),
    "stop": action("Stop", "Stop {name}?", True),
    "restart": action("Restart", "Restart {name}?"),
    "enable": action("Start at boot"),
    "disable": action("Don't start at boot", "Stop {name} from starting by itself? "
                      "It keeps running for now."),
    "reset": action("Clear failure"),
}
VITAL = re.compile(r"^(dbus|systemd-|user@|getty|polkit|NetworkManager|wpa_supplicant|iwd|sddm|gdm|"
                   r"greetd|ly|plasmalogin|wayland-|uwsm|hypr|pipewire|wireplumber|xdg-desktop)")


def flags(scope):
    return ["--user"] if scope == "user" else []


def listed(scope, kind="service"):
    """Unit name -> its state, whether it is loaded or only installed."""
    units = {}
    for item in json.loads(run("systemctl", *flags(scope), "list-unit-files",
                               f"--type={kind}", "-o", "json")):
        units[item["unit_file"]] = {"boot": item["state"], "active": "inactive",
                                    "sub": "dead", "about": ""}
    for item in json.loads(run("systemctl", *flags(scope), "list-units", "--all",
                               f"--type={kind}", "-o", "json")):
        if item["load"] == "not-found":
            continue
        unit = units.setdefault(item["unit"], {"boot": ""})
        unit.update(active=item["active"], sub=item["sub"], about=item["description"])
    return units


def failures(scope):
    """Failed units that are not services, such as scopes and mounts."""
    return {item["unit"]: {"boot": "", "active": "failed", "sub": item["sub"], "about": item["description"]}
            for item in json.loads(run("systemctl", *flags(scope), "list-units", "--failed", "-o", "json"))
            if not item["unit"].endswith(".service")}


def load(options):
    rows, failed, running = [], 0, 0
    for scope in ("system", "user"):
        for name, unit in {**listed(scope), **failures(scope)}.items():
            if name.endswith("@.service"):  # A template, not a service of its own.
                continue
            active, boot = unit["active"], unit["boot"]
            live, broken = active in ("active", "activating", "reloading"), active == "failed"
            failed, running = failed + broken, running + (unit["sub"] == "running")
            actions = (["restart", "stop"] if live else ["start"]) \
                if boot != "masked" and name.endswith(".service") else []
            if boot in ("enabled", "enabled-runtime"):
                actions.append("disable")
            elif boot == "disabled":
                actions.append("enable")
            if broken:
                actions.append("reset")
            rows.append(row(
                f"{scope}:{name}",
                {"name": name.removesuffix(".service").replace("\\x2d", "-"), "about": unit["about"],
                 "state": "Failed" if broken else "Running" if unit["sub"] == "running"
                 else "Finished" if live else "Stopped",
                 "boot": {"enabled": "Yes", "disabled": "No", "masked": "Blocked"}.get(boot, ""),
                 "scope": "Yours" if scope == "user" else "System"},
                None, "bad" if broken else "ok" if unit["sub"] == "running" else "muted",
                [scope] + (["running"] if unit["sub"] == "running" else [])
                + (["failed"] if broken else []), actions,
                warn="This one is important: without it you can lose your session, network or sign-in."
                if VITAL.match(name) else ""))
    return {
        "columns": [column("name", "Service", 250), column("about", "Description"),
                    column("state", "State", 80), column("boot", "At boot", 70),
                    column("scope", "Owner", 70)],
        "rows": rows, "actions": ACTIONS, "order": ["name", False],
        "filters": [["running", "Running"], ["failed", "Failed"], ["user", "Yours"],
                    ["system", "System"], ["", "All"]],
        "summary": f"{running} running, {failed} failed",
    }


def split(id):
    scope, name = id.split(":", 1)
    if scope not in ("system", "user") or name.startswith("-"):
        raise ToolError("Unknown service")
    return scope, name


def detail(id):
    scope, name = split(id)
    wanted = ["Description", "ActiveState", "SubState", "Result", "MainPID", "MemoryCurrent",
              "ActiveEnterTimestamp", "NRestarts", "FragmentPath", "TriggeredBy"]
    found = dict(line.split("=", 1) for line in
                 run("systemctl", *flags(scope), "show", "-p", ",".join(wanted), "--", name).splitlines()
                 if "=" in line)
    labels = {"Description": "About", "ActiveState": "State", "Result": "Last result",
              "MainPID": "Process", "ActiveEnterTimestamp": "Since", "NRestarts": "Restarts",
              "FragmentPath": "File", "TriggeredBy": "Started by"}
    lines = [[label, found[key]] for key, label in labels.items() if found.get(key) not in (None, "", "0")]
    if found.get("MemoryCurrent", "").isdigit():
        lines.insert(3, ["Memory", size(int(found["MemoryCurrent"]))])
    log = attempt("journalctl", *flags(scope), "-u", name, "-n", "40", "-q", "--no-pager",
                  "-o", "short-iso", "--no-hostname")
    return {"lines": lines, "text": log.strip() or "Nothing in the log"}


def act(name, id, form):
    scope, unit = split(id)
    if name not in ACTIONS:
        raise ToolError("Unknown action")
    verb = "reset-failed" if name == "reset" else name
    run("systemctl", *flags(scope), verb, "--", unit, timeout=180)
    return {"start": "Started", "stop": "Stopped", "restart": "Restarted", "reset": "Cleared",
            "enable": "Will start at boot:", "disable": "Won't start at boot:"}[name] \
        + " " + unit.removesuffix(".service")
