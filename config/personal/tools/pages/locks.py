"""File locks: which programs hold a file, folder or drive."""

import os
from pathlib import Path

import psutil

from common import ToolError, action, checkpoint, column, options, place, read, root, row, short, show
from pages import tasks

ACTIONS = {
    "end": tasks.ACTIONS["end"], "kill": tasks.ACTIONS["kill"], "show": action("Show in files"),
    "admin": action("Look as administrator"),
}


def links(pid):
    """Every path a process holds, and how."""
    base = f"/proc/{pid}"
    for name, how in (("cwd", "Working folder"), ("exe", "Running")):
        try:
            yield os.readlink(f"{base}/{name}"), how, None
        except OSError:
            pass
    try:
        for number in os.listdir(f"{base}/fd"):
            try:
                target = os.readlink(f"{base}/fd/{number}")
                if target.startswith("/"):
                    yield target, "Open", os.stat(f"{base}/fd/{number}").st_ino
            except OSError:
                pass
    except OSError:
        pass
    for line in read(f"{base}/maps").splitlines():
        parts = line.split(None, 5)
        if len(parts) == 6 and parts[5].startswith("/"):
            yield parts[5], "Loaded", None


def held():
    """(pid, inode) -> kind of lock."""
    found = {}
    for line in read("/proc/locks").splitlines():
        parts = line.split()
        if len(parts) >= 8 and parts[1] != "->":
            found[int(parts[4]), int(parts[5].rsplit(":", 1)[1])] = \
                "Locked for writing" if parts[3] == "WRITE" else "Locked for reading"
    return found


def load(opts):
    wanted = str(place(opts["path"])) if opts.get("path") else ""
    locks, rows, hidden = held(), {}, 0
    for process in psutil.process_iter(["pid", "name", "username", "create_time"]):
        checkpoint()
        info = process.info
        if not os.access(f"/proc/{info['pid']}/fd", os.R_OK):
            hidden += 1
            continue
        for path, how, inode in links(info["pid"]):
            how = locks.get((info["pid"], inode), how)
            locked = how.startswith("Locked")
            if wanted and path != wanted and not path.startswith(wanted.rstrip("/") + "/"):
                continue
            if not wanted and not locked:
                continue
            id = f"{info['pid']}:{info['create_time']}|{path}"
            if id in rows and not locked:
                continue
            rows[id] = row(
                id, {"name": info["name"], "pid": str(info["pid"]), "how": how, "file": short(path)},
                {"pid": info["pid"]}, "warn" if locked else "", ["locked"] if locked else [],
                ["end", "kill", "show"],
                warn="Your desktop depends on this: ending it can close your session."
                if info["name"] in tasks.VITAL else "")
    return {
        "inputs": [{"id": "path", "label": "File or folder", "value": opts.get("path", ""), "browse": True}],
        "columns": [column("name", "Program", 170), column("pid", "PID", 70, right=True),
                    column("how", "How", 140), column("file", "File")],
        "rows": list(rows.values()), "actions": ACTIONS, "order": ["name", False],
        "toolbar": ["admin"] if wanted else [],
        "filters": [["", "All"], ["locked", "Locked"]],
        "empty": "None of your programs are using it" if wanted else "No locked files",
        "summary": ("Everything using it" if wanted else "All locked files. Choose one to see what uses it")
        + f"; {hidden} system processes not shown",
    }


def detail(id):
    process, path = id.split("|", 1)
    found = tasks.detail(process)
    return {"lines": [["File", path], *found["lines"]], "text": found["text"]}


def act(name, id, form):
    if name == "admin":
        path = place(options().get("path"))
        # lsof answers 1 when nothing uses the path.
        text = root("lsof", "-w", "+D" if path.is_dir() else "--", str(path), ok=(0, 1)).strip()
        return {"message": "Looked at every process", "title": short(path),
                "output": text or "Nothing is using it"}
    process, path = id.split("|", 1)
    if name == "show":
        if not Path(path).exists():
            raise ToolError("That file has been deleted, but the program still holds it")
        show(path)
        return "Shown in your file manager"
    return tasks.act(name, process, form)
