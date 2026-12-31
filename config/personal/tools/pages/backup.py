"""Backups to another folder or drive, and snapshots of your home folder."""

import json
import os
import re
import shlex
import shutil
import sys
import time
from pathlib import Path

from backup_job import STORE, config, ready, versions
from common import (HOME, ToolError, action, attempt, column, field, filesystem, launch, must_type, one_line, place,
                    row, run, short, slug, typed, when)

WORKER = Path(__file__).resolve().parent.parent / "backup_job.py"

ACTIONS = {
    "add": action("New backup", form=[
        field("name", "Name", "Projects"), field("from", "Folder to back up", "~/projects"),
        field("to", "Keep it in", "/run/media/you/drive"),
        field("skip", "Caches and build folders", options=["Leave out", "Include"], value="Leave out"),
        field("keep", "Versions to keep", value="7")]),
    "run": action("Back up now"),
    "every": action("Schedule", form=[field("when", "When", "daily, or Sun 20:00")]),
    "browse": action("Open folder"),
    "restore": action("Restore", form=[field("inside", "File or folder inside it", "Empty restores everything")]),
    "drop": action("Delete version", "Delete this version of {name}? Other versions stay complete.", True),
    "remove": action("Remove backup", "Stop backing up {name}? The versions already made stay where they are.", True),
    "snapshot": action("Snapshot home", form=[field("about", "Note", "Before cleaning up")]),
    "unsnap": action("Delete snapshot", "Delete snapshot {name}? Space held only by it comes back.", True),
}


def jobs():
    for path in sorted(STORE.glob("*.json")):
        try:
            yield json.loads(path.read_text())
        except ValueError:
            continue


def status(id):
    try:
        found = json.loads((STORE / f"{id}.status").read_text())
    except (OSError, ValueError):
        return {}
    if found["state"] == "running" and not Path(f"/proc/{found['pid']}").exists():
        found.update(state="failed", text="It was interrupted")
    return found


def snapshots():
    try:
        found = json.loads(attempt("snapper", "-c", "home", "--jsonout", "list", default="{}", timeout=20))
        return [s for s in found.get("home", []) if s["number"]]
    except ValueError:
        return []


def load(opts):
    rows, busy = [], False
    for job in jobs():
        made, now = versions(job), status(job["id"])
        state = now.get("state", "")
        busy = busy or state == "running"
        try:
            ready(job)
            problem = ""
        except ToolError as error:
            problem = str(error)
        old = not made or time.time() - made[-1].stat().st_ctime > 14 * 86400
        rows.append(row(
            "job:" + job["id"],
            {"name": job["name"], "about": f"{short(job['from'])} → {short(job['to'])}",
             "date": when(time.mktime(time.strptime(made[-1].name, "%Y-%m-%d_%H%M%S"))) if made else "Never",
             "state": now.get("text") or "Running" if state == "running" else "Failed" if state == "failed"
             else problem or ("Some files skipped" if state == "partial" else "Getting old" if old else "Good")},
            None, "ok" if state == "running" else "bad" if state == "failed" else "warn" if problem or old
            or state == "partial" else "ok", ["job"],
            ["remove"] if problem else [] if state == "running" else ["run", "every", "browse", "remove"]))
        for path in reversed(made):
            stamp = time.mktime(time.strptime(path.name, "%Y-%m-%d_%H%M%S"))
            rows.append(row(
                f"version:{job['id']}:{path.name}",
                {"name": "    " + path.name, "about": job["name"], "date": when(stamp), "state": ""},
                {}, "", ["version"], [] if state == "running" else ["restore", "browse", "drop"]))
    for item in reversed(snapshots()):
        rows.append(row(
            f"snapshot:{item['number']}",
            {"name": f"Snapshot {item['number']}", "about": item["description"],
             "date": item["date"][:16], "state": item["cleanup"].capitalize() or "Kept"},
            None, "muted", ["snapshot"], ["unsnap"]))
    return {
        "columns": [column("name", "Name", 210), column("about", "What"), column("date", "Made", 140),
                    column("state", "State", 190)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["add", "snapshot"], "refresh": 2000 if busy else 0,
        "filters": [["", "All"], ["job", "Backups"], ["snapshot", "Snapshots"]],
        "summary": "Snapshots are on the same drive: they undo mistakes, but don't survive a broken drive",
    }


def detail(id):
    kind, rest = id.split(":", 1)
    if kind == "job":
        job, now = config(rest), status(rest)
        return {"lines": [["From", job["from"]], ["To", f"{job['to']}/{job['id']}"], ["Keeps", f"{job['keep']} versions"],
                          ["Leaves out", "Caches and build folders" if job["skip"] else "Nothing"]],
                "text": "\n".join(filter(None, (now.get("text"), now.get("problems"))))}
    if kind == "version":
        id_, stamp = rest.split(":")
        return {"lines": [["Folder", str(Path(config(id_)["to"]) / id_ / stamp)]]}
    return {"lines": [["Number", rest], ["Covers", "Your whole home folder"]],
            "text": f"To get a file back, open a terminal:\nsudo ls /home/.snapshots/{rest}/snapshot/{HOME.name}"}


def start(id, *args):
    if status(id).get("state") == "running":
        raise ToolError("It is already running")
    # Its own unit, so it carries on when this window closes.
    run("systemd-run", "--user", "--collect", "--quiet", f"--unit=personal-backup-{id}", "--nice=10",
        *([f"--setenv=XDG_STATE_HOME={os.environ['XDG_STATE_HOME']}"] if os.environ.get("XDG_STATE_HOME") else []),
        sys.executable, str(WORKER), *args)
    time.sleep(0.6)


def add(form):
    name = one_line(form.get("name"), "Name")
    source, target = place(form.get("from"), "folder"), place(form.get("to"), "folder")
    if target == source or source in target.parents:
        raise ToolError("Keep the backup outside the folder it copies")
    if not os.access(target, os.W_OK):
        raise ToolError(f"You can't write to {target}")
    kind, _, drive = filesystem(target)
    if kind in ("vfat", "exfat"):
        raise ToolError(f"{kind} drives can't hold this kind of backup. Use one formatted as ext4 or btrfs.")
    keep = (form.get("keep") or "7").strip()
    if not re.fullmatch(r"[1-9]\d{0,2}", keep):
        raise ToolError("Versions to keep must be a number from 1 to 999")
    id = slug(name)
    if (STORE / f"{id}.json").exists() or (target / id).exists():
        raise ToolError("There is already a backup with that name")
    STORE.mkdir(parents=True, exist_ok=True)
    (STORE / f"{id}.json").write_text(json.dumps({
        "id": id, "name": name, "from": str(source), "to": str(target), "drive": drive,
        "skip": form.get("skip") != "Include", "keep": int(keep)}))
    same = filesystem(source)[1].split("[")[0] == filesystem(target)[1].split("[")[0]
    return f"{name} is set up. Select it to back up now." \
        + (" It is on the same drive, so a broken drive would lose both." if same else "")


def act(name, id, form):
    if name == "add":
        return add(form)
    if name == "snapshot":
        about = (form.get("about") or "").strip() or "Made by hand"
        run("snapper", "-c", "home", "create", "-d", one_line(about, "Note"), timeout=60)
        return "Snapshot made"
    kind, rest = id.split(":", 1)
    if kind == "snapshot" and name == "unsnap" and rest.isdigit() and int(rest):
        run("snapper", "-c", "home", "delete", rest, timeout=120)
        return f"Deleted snapshot {rest}"
    if kind == "version":
        id_, stamp = rest.split(":")
        job = config(id_)
        path = next((p for p in versions(job) if p.name == stamp), None)
        if not path:
            raise ToolError("That version is gone")
        if name == "browse":
            launch("xdg-open", str(path))
            return "Opened"
        if name == "restore":
            inside = (form.get("inside") or "").strip().strip("/")
            source = path / inside
            if ".." in Path(inside).parts or not source.exists():
                raise ToolError(f"{inside} is not in that version")
            target = HOME / "Restored" / f"{id_}-{stamp}-{time.strftime('%H%M%S')}"
            start(id_, "restore", id_, stamp, inside, str(target))
            return f"Restoring to {short(target)}. Your current files are not touched."
        if name == "drop":
            shutil.rmtree(path)
            return "Deleted"
    if kind == "job":
        job = config(rest)
        if name == "run":
            ready(job)
            start(rest, "run", rest)
            return "The backup is running. You can close this window."
        if name == "every":
            from pages import schedule
            return schedule.add({"name": f"Backup {job['name']}", "when": form.get("when"),
                                 "command": shlex.join(["python3", str(WORKER), "run", rest])})
        if name == "browse":
            launch("xdg-open", str(Path(job["to"]) / rest) if versions(job) else job["to"])
            return "Opened"
        if name == "remove":
            for path in STORE.glob(f"{rest}.*"):
                path.unlink()
            return "Removed. Delete its scheduled task too, if you made one."
    raise ToolError("Unknown action")
