"""Temporary files and caches: a window on cache-clean and tmp-clean."""

import os
import re
import shutil
from pathlib import Path

from common import HOME, ToolError, action, attempt, checkpoint, column, options, row, run, short, size, terminal

BIN = Path(__file__).resolve().parents[4] / "bin"
CACHES, TEMP = str(BIN / "cache-clean"), str(BIN / "tmp-clean")
AGES = {"Untouched for a day": "1", "Untouched for 3 days": "3", "Untouched for a week": "7"}
UNITS = {"": 1, "K": 1 << 10, "M": 1 << 20, "G": 1 << 30, "T": 1 << 40}
LINE = re.compile(r"^  (keep|skip|would)\s+(.+?)\s+([\d.]+)([KMGT]?)(?:\s+\((.*)\))?$")

ACTIONS = {
    "clear": action("Clear", "Clear {name}? Apps rebuild it when they need it."),
    "large": action("Clear large caches", "Clear every cache over its limit? Open apps are skipped."),
    "temp": action("Clean /tmp", "Delete your old files in /tmp? Files in use and unsaved git work are kept."),
    "system": action("System clean-up", "Trim old packages, crash dumps and logs? A terminal opens for your password."),
    "empty": action("Empty", "Delete everything in the trash for good?", True),
}


def trash_folder():
    return Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share") / "Trash"


def empty_trash():
    """gio can only do this with gvfs installed, so the folder is emptied directly."""
    base = trash_folder()

    def unlock(function, path, error):
        # Some tools leave read-only folders, whose contents can't be removed as they are.
        if not isinstance(error, PermissionError):
            raise error
        for item in (os.path.dirname(path), path):
            if not os.path.islink(item) and os.path.isdir(item):
                os.chmod(item, 0o700)
        if function in (os.unlink, os.rmdir):
            function(path)
        else:
            shutil.rmtree(path)

    count = failed = 0
    for part in ("files", "expunged"):
        folder = base / part
        if folder.is_symlink() or not folder.is_dir():
            continue
        for item in list(folder.iterdir()):
            checkpoint(f"Deleting {item.name}")
            try:
                if item.is_dir() and not item.is_symlink():
                    shutil.rmtree(item, onexc=unlock)
                else:
                    item.unlink()
                # The note of where it came from goes only once the item is gone.
                (base / "info" / f"{item.name}.trashinfo").unlink(missing_ok=True)
                count += 1
            except OSError:
                failed += 1
    (base / "directorysizes").unlink(missing_ok=True)
    if failed:
        raise ToolError(f"Deleted {count}, but {failed} could not be deleted. They may belong to another user.")
    return f"Deleted {count} items. Home snapshots can hold the space for up to a week."


def age():
    return AGES.get(options().get("age"), "1")


def load(opts):
    chosen = opts.get("age") if opts.get("age") in AGES else list(AGES)[0]
    rows, total = [], 0

    def add(id, name, used, state, tone, about, actions, tag):
        rows.append(row(id, {"name": name, "size": size(used), "state": state, "about": about},
                        {"size": used}, tone, [tag], actions))

    for line in run(CACHES, "-n", timeout=90, ok=None).splitlines():
        if not (match := LINE.match(line)):
            continue
        state, name, number, unit, about = match.groups()
        used = float(number) * UNITS[unit]
        total += used
        add("cache:" + name, name, used, {"keep": "Under its limit", "skip": "App is open", "would": "Over its limit"}[state],
            "warn" if state == "would" else "muted" if state == "skip" else "",
            {"skip": "Close the app first"}.get(state, about or ""), [] if state == "skip" else ["clear"], "cache")
    uv = HOME / ".cache/uv"
    if uv.is_dir():
        used = int(attempt("du", "-sxB1", str(uv), ok=None, timeout=60).split()[0])
        add("cache:uv", "uv", used, "", "", "Clears only what no project needs", ["clear"], "cache")
    out = run(TEMP, "-n", "-d", AGES[chosen], timeout=90, ok=None)
    for line in out.splitlines():
        if match := re.match(r"^\s+([\d.]+)([KMGT]?)\s+(/\S.*)$", line):
            used = float(match[1]) * UNITS[match[2]]
            add("temp:" + match[3], match[3], used, "Will go", "warn", "Old and not in use", [], "temp")
        elif match := re.match(r"^\s+kept \((.*)\): (.*)$", line):
            add("temp:" + match[2], match[2], 0, "Kept", "muted", match[1].capitalize(), [], "temp")
    promise = next((line for line in out.splitlines() if line.startswith("Would remove")), "")
    bin_ = trash_folder()
    if (bin_ / "files").is_dir() and any((bin_ / "files").iterdir()):
        used = int(attempt("du", "-sxB1", str(bin_), ok=None, timeout=60).split()[0])
        add("trash", "Trash", used, "", "", short(bin_), ["empty"], "cache")
    return {
        "columns": [column("name", "Name"), column("size", "Size", 90, right=True), column("state", "State", 130),
                    column("about", "About", 260)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["large", "temp", "system"], "order": ["size", True],
        "filters": [["cache", "Caches"], ["temp", "Temporary files"], ["", "All"]],
        "selects": [{"id": "age", "options": list(AGES), "value": chosen}],
        "summary": f"{size(total)} in app caches. /tmp: {promise.split('.  ')[0].split('. Kept')[0].lower() or 'nothing to do'}",
    }


def detail(id):
    return {"lines": [["Item", id.split(":", 1)[-1]]]}


def act(name, id, form):
    if name == "clear" and id.startswith("cache:"):
        out = run(CACHES, "--only", id[6:], timeout=300)
    elif name == "large":
        out = run(CACHES, timeout=300)
    elif name == "temp":
        out = run(TEMP, "-d", age(), timeout=300)
    elif name == "system":
        terminal("System clean-up", CACHES, "-s")
        return "Continue in the terminal"
    elif name == "empty" and id == "trash":
        return empty_trash()
    else:
        raise ToolError("Unknown action")
    if "skip " in out and name == "clear":
        raise ToolError("The app is open. Close it first.")
    last = next((line for line in reversed(out.splitlines()) if line.startswith(("Cleared", "Removed"))), "Done")
    return "Cleaned uv" if id == "cache:uv" else last
