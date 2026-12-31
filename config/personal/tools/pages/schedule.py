"""Scheduled tasks: systemd timers, and new ones of your own."""

import json
import os
import re
import time
from pathlib import Path

from common import HOME, ToolError, action, attempt, column, field, one_line, read, row, run, slug, span, when
from pages.services import flags, listed

UNITS = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "systemd/user"
OWN = re.compile(r"task-[a-z0-9-]+\.timer")

ACTIONS = {
    "run": action("Run now", "Run {name} now?"),
    "enable": action("Turn on"),
    "disable": action("Turn off", "Turn off {name}? It won't run until you turn it on again."),
    "delete": action("Delete", "Delete the task {name}?", True),
    "add": action("New task", form=[
        field("name", "Name", "Back up notes"),
        field("command", "Command", "rsync -a ~/notes /mnt/backup"),
        field("when", "When", "daily, hourly, Mon 09:00, *-*-* 18:30")]),
}


def load(options):
    rows, now = [], time.time()
    for scope in ("user", "system"):
        times = {t["unit"]: t for t in json.loads(
            run("systemctl", *flags(scope), "list-timers", "--all", "-o", "json"))}
        for name, unit in listed(scope, "timer").items():
            if name.endswith("@.timer"):
                continue
            own = scope == "user" and OWN.fullmatch(name) is not None
            on = unit["active"] == "active"
            clock = times.get(name, {})
            coming, last = (clock.get("next") or 0) / 1e6, (clock.get("last") or 0) / 1e6
            known = on and now - 60 < coming < now + 10 * 365 * 86400
            title = unit["about"] if own and unit["about"] else name.removesuffix(".timer")
            rows.append(row(
                f"{scope}:{name}",
                {"name": title, "next": f"{when(coming)} (in {span(coming - now)})" if known else "",
                 "last": when(last) if last else "Never", "state": "On" if on else "Off",
                 "scope": "Yours" if scope == "user" else "System"},
                {"next": coming if known else 9e12, "last": last}, "ok" if on else "muted",
                [scope] + (["on"] if on else []),
                ["run", "disable" if on else "enable"] + (["delete"] if own else [])))
    return {
        "columns": [column("name", "Task"), column("next", "Next run", 210),
                    column("last", "Last run", 120), column("state", "State", 60),
                    column("scope", "Owner", 70)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["add"], "order": ["next", False],
        "filters": [["on", "On"], ["user", "Yours"], ["system", "System"], ["", "All"]],
        "summary": f"{sum('on' in r['tags'] for r in rows)} tasks on",
    }


def split(id):
    scope, name = id.split(":", 1)
    if scope not in ("system", "user") or not name.endswith(".timer") or name.startswith("-"):
        raise ToolError("Unknown task")
    return scope, name


def service(scope, name):
    return attempt("systemctl", *flags(scope), "show", "-p", "Unit", "--value", "--", name).strip() \
        or name.replace(".timer", ".service")


def detail(id):
    scope, name = split(id)
    target = service(scope, name)
    result = attempt("systemctl", *flags(scope), "show", "-p", "Result", "--value", "--", target).strip()
    log = attempt("journalctl", *flags(scope), "-u", target, "-n", "20", "-q", "--no-pager",
                  "-o", "short-iso", "--no-hostname").strip()
    return {"lines": [["Timer", name], ["Runs", target], ["Last result", result or "Unknown"]],
            "text": attempt("systemctl", *flags(scope), "cat", "--", name, target, ok=None).strip()
            + "\n\n" + (log or "Nothing in the log")}


def escaped(command):
    """Quote a shell command for systemd, which has its own \\, ", $ and % rules."""
    for old, new in (("\\", "\\\\"), ('"', '\\"'), ("$", "$$"), ("%", "%%")):
        command = command.replace(old, new)
    return f'"{command}"'


def add(form):
    title = one_line(form.get("name"), "Name")
    command = one_line(form.get("command"), "Command")
    moment = one_line(form.get("when"), "When")
    try:
        plan = run("systemd-analyze", "calendar", "--", moment)
    except ToolError:
        raise ToolError(f"“{moment}” is not a time systemd knows. Try daily, Mon 09:00 or *-*-* 18:30") \
            from None
    base = UNITS / f"task-{slug(title)}"
    timer, job = base.with_name(base.name + ".timer"), base.with_name(base.name + ".service")
    if timer.exists() or job.exists():
        raise ToolError("There is already a task with that name")
    UNITS.mkdir(parents=True, exist_ok=True)
    about = title.replace("%", "%%")
    job.write_text(f"[Unit]\nDescription={about}\n\n[Service]\nType=oneshot\n"
                   f"ExecStart=/usr/bin/bash -c {escaped(command)}\n")
    timer.write_text(f"[Unit]\nDescription={about}\n\n[Timer]\nOnCalendar={moment.replace('%', '%%')}\n"
                     "Persistent=true\n\n[Install]\nWantedBy=timers.target\n")
    try:
        run("systemctl", "--user", "daemon-reload")
        run("systemctl", "--user", "enable", "--now", timer.name)
    except ToolError:
        timer.unlink(missing_ok=True)
        job.unlink(missing_ok=True)
        attempt("systemctl", "--user", "daemon-reload")
        raise
    coming = re.search(r"Next elapse: (.+)", plan)
    return f"{title} is on" + (f". Next run: {coming[1]}" if coming else "")


def act(name, id, form):
    if name == "add":
        return add(form)
    scope, unit = split(id)
    if name == "run":
        run("systemctl", *flags(scope), "start", "--no-block", "--", service(scope, unit), timeout=180)
        return "Started"
    if name in ("enable", "disable"):
        run("systemctl", *flags(scope), name, "--now", "--", unit, timeout=180)
        return "Turned on" if name == "enable" else "Turned off"
    if name == "delete" and scope == "user" and OWN.fullmatch(unit):
        run("systemctl", "--user", "disable", "--now", "--", unit)
        for path in (UNITS / unit, UNITS / unit.replace(".timer", ".service")):
            path.unlink(missing_ok=True)
        run("systemctl", "--user", "daemon-reload")
        return "Deleted"
    raise ToolError("Unknown action")
