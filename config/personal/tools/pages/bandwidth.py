"""Bandwidth use per day, month and network."""

import time
from collections import defaultdict

from common import ToolError, action, attempt, column, field, row, run, size
from traffic_log import book, locked, month_total, record, store

TIMER = "personal-traffic.timer"
VIEWS = ["By day", "By month"]


def load(opts):
    view = opts.get("view") if opts.get("view") in VIEWS else VIEWS[0]
    record()
    data = book()
    on = attempt("systemctl", "--user", "is-active", TIMER, ok=None).strip() == "active"
    groups = defaultdict(lambda: [0, 0])
    for day, networks in data["days"].items():
        for network, (got, sent) in networks.items():
            total = groups[day if view == VIEWS[0] else day[:7], network]
            total[0], total[1] = total[0] + got, total[1] + sent
    most = max((sum(v) for v in groups.values()), default=1) or 1
    rows = [row(f"{when}|{network}",
                {"name": when, "network": network, "bar": "", "down": size(got), "up": size(sent), "total": size(got + sent)},
                {"bar": (got + sent) / most * 100, "down": got, "up": sent, "total": got + sent})
            for (when, network), (got, sent) in groups.items()]
    days = sorted(data["days"])[-60:]
    series = [sum(sum(v) for v in data["days"][d].values()) for d in days]
    today, month = time.strftime("%Y-%m-%d"), month_total(data, time.strftime("%Y-%m"))
    used = sum(sum(v) for v in data["days"].get(today, {}).values())
    limit = data["limit"]
    return {
        "cards": [{"name": "Today", "value": size(used), "detail": "The graph shows one point per day", "history": series,
                   "top": max(*series, 1) if len(series) > 1 else max(sum(series), 1)},
                  {"name": "This month", "value": size(month), "detail": f"{month / limit * 100:.0f}% of {size(limit)}" if limit
                   else "No limit set", "history": [], "top": 1}],
        "columns": [column("name", "Date", 110), column("network", "Network"), column("bar", "", 160, bar=True),
                    column("down", "Download", 100, right=True), column("up", "Upload", 100, right=True),
                    column("total", "Total", 100, right=True)],
        "rows": rows, "order": ["name", True], "plain": True, "filters": [],
        "selects": [{"id": "view", "options": VIEWS, "value": view}],
        "actions": {"limit": action("Set monthly limit", form=[field("amount", "Limit in GB", "Empty for no limit")]),
                    "on": action("Start recording"),
                    "off": action("Stop recording", "Stop keeping track in the background?")},
        "toolbar": ["limit", "off" if on else "on"],
        "summary": "Counting every 5 minutes" if on else "Only counting while this page is open",
        "empty": "Counting starts now. Come back later.",
    }


def detail(id):
    return {"lines": []}


def act(name, id, form):
    if name == "limit":
        text = (form.get("amount") or "0").strip().replace(",", ".")
        try:
            limit = float(text or 0)
        except ValueError:
            limit = -1
        if not 0 <= limit < 1e6:
            raise ToolError("Give the limit as a number of GB")
        with locked():
            data = book()
            data.update(limit=int(limit * 1024 ** 3), warned="")
            store(data)
        return f"You get a notification at {limit:g} GB" if limit else "No limit"
    if name in ("on", "off"):
        run("systemctl", "--user", "enable" if name == "on" else "disable", "--now", TIMER)
        return "Recording" if name == "on" else "Stopped"
    raise ToolError("Unknown action")
