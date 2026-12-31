"""Drive health (SMART), read through UDisks so no password is needed."""

import json
import time
from collections import deque

from common import STATE, ToolError, action, attempt, column, row, run, size, span, when

BUS = "org.freedesktop.UDisks2"
NVME, ATA = f"{BUS}.NVMe.Controller", f"{BUS}.Drive.Ata"
LOG = STATE / "drive-health.json"
heat = {}


def drives():
    """Object path -> (kind, everything known) for drives that report their health."""
    objects = json.loads(run("busctl", "call", BUS, "/org/freedesktop/UDisks2",
                             "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", "--json=short"))["data"][0]
    found = {}
    for path, interfaces in objects.items():
        kind = next((k for k in (NVME, ATA) if k in interfaces), None)
        if not kind:
            continue
        attempt("busctl", "call", BUS, path, kind, "SmartUpdate", "a{sv}", "0")
        facts = {k: v["data"] for name in (f"{BUS}.Drive", kind) for k, v in interfaces[name].items()}
        if kind == NVME:
            try:
                extra = json.loads(run("busctl", "call", BUS, path, kind, "SmartGetAttributes", "a{sv}", "0",
                                       "--json=short"))["data"][0]
                facts.update({k: v["data"] for k, v in extra.items()})
            except (ToolError, ValueError, KeyError):
                pass
        found[path] = kind, facts
    return found


def judge(kind, f):
    """(tone, name, value, meaning) for each thing worth knowing."""
    if kind == ATA:
        bad, failing = max(0, f.get("SmartNumBadSectors", 0)), f.get("SmartFailing")
        yield "bad" if failing else "ok", "Own verdict", "Failing" if failing else "Healthy", \
            "Copy your files off now" if failing else "What the drive says about itself"
        yield "warn" if bad else "ok", "Bad sectors", str(bad), "Growing numbers mean the drive is dying"
        yield "", "Powered on", span(f.get("SmartPowerOnSeconds", 0)), ""
        return
    warnings = f.get("SmartCriticalWarning") or []
    yield "bad" if warnings else "ok", "Own verdict", ", ".join(warnings) or "Healthy", \
        "Copy your files off now" if warnings else "What the drive says about itself"
    if "percent_used" in f:
        used = f["percent_used"]
        yield "bad" if used >= 100 else "warn" if used >= 80 else "ok", "Wear", f"{used}% used", \
            "At 100% the drive has reached its rated life"
        spare, least = f["avail_spare"], f["spare_thresh"]
        yield "bad" if spare <= least else "ok", "Spare blocks", f"{spare}% left", f"Worrying below {least}%"
        errors = f["media_errors"]
        yield "bad" if errors else "ok", "Data errors", str(errors), "Reads or writes the drive could not repair"
        yield "", "Written", size(f["total_data_written"]), "Over its whole life"
        yield "", "Read", size(f["total_data_read"]), "Over its whole life"
        yield "", "Started", f"{f['power_cycles']} times", ""
        yield "", "Sudden power cuts", str(f["unsafe_shutdowns"]), \
            "Turned off without a shutdown: crashes, or holding the power button"
        hot = f.get("warning_temp_time", 0) + f.get("critical_temp_time", 0)
        yield "warn" if hot else "ok", "Time too hot", span(hot * 60), ""
    yield "", "Powered on", f"{f.get('SmartPowerOnHours', 0)} hours", ""
    test, left = f.get("SmartSelftestStatus", ""), f.get("SmartSelftestPercentRemaining", -1)
    yield "bad" if "fail" in test or "error" in test else "", "Last self-test", \
        f"Running, {left}% left" if left > 0 else {"success": "Passed", "aborted": "Stopped early"}.get(
            test, test.replace("_", " ").capitalize() or "Never"), ""


def remember(found):
    """One note per day and drive, to see how fast it wears."""
    try:
        log = json.loads(LOG.read_text())
    except (OSError, ValueError):
        log = {}
    before, today = json.dumps(log), time.strftime("%Y-%m-%d")
    for _, f in found.values():
        if "total_data_written" in f:
            log.setdefault(f["Serial"], {}).setdefault(today, [f["percent_used"], f["total_data_written"]])
    if json.dumps(log) != before:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        LOG.write_text(json.dumps(log))
    return log


def load(opts):
    found, rows, cards = drives(), [], []
    log = remember(found)
    for path, (kind, f) in found.items():
        model = f["Model"]
        warm = f.get("SmartTemperature", 0) - 273
        if warm > 0:
            points = heat.setdefault(path, deque(maxlen=60))
            points.append(round(warm))
            cards.append({"name": model[:22], "value": f"{warm:.0f}°C", "detail": size(f["Size"]),
                          "history": list(points), "top": 100})
        items = list(judge(kind, f))
        days = sorted(log.get(f["Serial"], {}).items())
        if len(days) > 1:
            gone = (time.mktime(time.strptime(days[-1][0], "%Y-%m-%d"))
                    - time.mktime(time.strptime(days[0][0], "%Y-%m-%d"))) / 86400
            items.append(("", "Written per day", size((days[-1][1][1] - days[0][1][1]) / gone),
                          f"Measured since {days[0][0]}"))
        for tone, name, value, meaning in items:
            rows.append(row(f"{path}:{name}", {"name": name, "value": value, "drive": model, "about": meaning},
                            None, tone, ["problem"] if tone in ("warn", "bad") else [], ["test", "stop"]))
    return {
        "cards": cards, "rows": rows, "refresh": 15000,
        "columns": [column("drive", "Drive", 230), column("name", "Measure", 150), column("value", "Value", 170),
                    column("about", "Meaning")],
        "actions": {"test": action("Start self-test", "Run the short self-test on this drive? It takes about two "
                                   "minutes and you can keep working."),
                    "stop": action("Stop self-test")},
        "filters": [["", "All"], ["problem", "Problems"]],
        "summary": f"{sum('problem' in r['tags'] for r in rows) or 'No'} problems",
        "empty": "No problems found" if rows else "No drive here reports its health",
    }


def detail(id):
    path = id.rsplit(":", 1)[0]
    kind, f = drives()[path]
    return {"lines": [["Model", f["Model"]], ["Serial", f["Serial"]], ["Firmware", f.get("Revision", "")],
                      ["Size", size(f["Size"])], ["Checked", when(f.get("SmartUpdated", 0))]]}


def act(name, id, form):
    path = id.rsplit(":", 1)[0]
    found = drives()
    if path not in found or name not in ("test", "stop"):
        raise ToolError("That drive is gone")
    kind = found[path][0]
    if name == "test":
        run("busctl", "call", BUS, path, kind, "SmartSelftestStart", "sa{sv}", "short", "0", timeout=180)
        return "The self-test is running"
    run("busctl", "call", BUS, path, kind, "SmartSelftestAbort", "a{sv}", "0", timeout=180)
    return "Stopped"
