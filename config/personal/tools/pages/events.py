"""Event viewer: the system journal."""

import json
from datetime import datetime

from common import ToolError, column, row, run

LEVELS = ["Critical", "Critical", "Critical", "Error", "Warning", "Notice", "Info", "Debug"]
SHOW = {"Errors": "3", "Warnings and errors": "4", "Everything": "7"}
WHEN = {"This boot": ["-b"], "Last boot": ["-b", "-1"], "Last hour": ["--since", "-1h"],
        "Last 7 days": ["--since", "-7d"]}
FIELDS = "PRIORITY,SYSLOG_IDENTIFIER,MESSAGE,_PID,_COMM,_EXE,_SYSTEMD_UNIT,_SYSTEMD_USER_UNIT"


def text(value):
    if isinstance(value, list):  # Messages that are not plain text arrive as bytes.
        try:
            return bytes(value).decode(errors="replace")
        except (TypeError, ValueError):
            return " ".join(map(str, value))
    return str(value or "")


def entry(line):
    item = json.loads(line)
    level = int(item.get("PRIORITY") or 6)
    return item, level, datetime.fromtimestamp(int(item["__REALTIME_TIMESTAMP"]) / 1e6)


def load(options):
    level = options.get("level") if options.get("level") in SHOW else "Warnings and errors"
    period = options.get("period") if options.get("period") in WHEN else "This boot"
    out = run("journalctl", "-q", "--no-pager", "-r", "-n", "600", "-p", SHOW[level],
              *WHEN[period], "-o", "json", f"--output-fields={FIELDS}", timeout=40, ok=None)
    rows = []
    for line in out.splitlines():
        try:
            item, rank, moment = entry(line)
        except (ValueError, KeyError):
            continue
        source = text(item.get("SYSLOG_IDENTIFIER") or item.get("_COMM") or "unknown")
        rows.append(row(
            item["__CURSOR"],
            {"time": moment.strftime("%d %b %H:%M:%S"), "level": LEVELS[rank], "source": source,
             "message": " ".join(text(item.get("MESSAGE")).split())[:300]},
            {"time": moment.timestamp(), "level": rank},
            "bad" if rank <= 3 else "warn" if rank == 4 else "",
            ["kernel" if source == "kernel" else "apps"]))
    return {
        "columns": [column("time", "Time", 130), column("level", "Level", 75),
                    column("source", "Source", 160), column("message", "Message")],
        "rows": rows, "actions": {}, "order": ["time", True],
        "filters": [["", "All"], ["apps", "Programs"], ["kernel", "Kernel"]],
        "selects": [{"id": "level", "options": list(SHOW), "value": level},
                    {"id": "period", "options": list(WHEN), "value": period}],
        "summary": f"{len(rows)} events" + (", newest 600 shown" if len(rows) >= 600 else ""),
    }


def detail(id):
    out = run("journalctl", "-q", "--no-pager", "-n", "1", f"--cursor={id}", "-o", "json")
    if not out.strip():
        raise ToolError("That event is no longer in the journal")
    item, rank, moment = entry(out.splitlines()[0])
    lines = [["Time", moment.strftime("%A %d %B %Y, %H:%M:%S")], ["Level", LEVELS[rank]]]
    for label, key in (("Source", "SYSLOG_IDENTIFIER"), ("Program", "_EXE"), ("Process", "_PID"),
                       ("Service", "_SYSTEMD_UNIT"), ("Your service", "_SYSTEMD_USER_UNIT")):
        if item.get(key):
            lines.append([label, text(item[key])])
    return {"lines": lines, "text": text(item.get("MESSAGE"))}


def act(name, id, form):
    raise ToolError("Unknown action")
