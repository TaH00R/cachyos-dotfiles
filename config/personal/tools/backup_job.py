#!/usr/bin/env python3
"""Runs one backup or restore. Started by the Backups page or a scheduled task.

Each run makes a dated folder that looks complete. Files that did not change are
hard links to the previous run, so they take no extra space.
"""

import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from common import STATE, ToolError, filesystem

STORE = STATE / "backups"
STAMP = re.compile(r"\d{4}-\d\d-\d\d_\d{6}")
SKIP = [".cache/", "node_modules/", ".venv/", "venv/", "__pycache__/", ".gradle/caches/", ".local/share/Trash/",
        ".next/", "*.tmp", ".cargo/registry/"]


def config(id):
    if not re.fullmatch(r"[a-z0-9-]+", id):
        raise ToolError("Unknown backup")
    try:
        return json.loads((STORE / f"{id}.json").read_text())
    except (OSError, ValueError):
        raise ToolError("That backup no longer exists") from None


def versions(job):
    base = Path(job["to"]) / job["id"]
    return sorted(p for p in base.glob("*") if STAMP.fullmatch(p.name) and p.is_dir()) if base.is_dir() else []


def ready(job):
    """Refuse when the drive is absent, so nothing fills the folder underneath it."""
    if not Path(job["from"]).is_dir():
        raise ToolError(f"{job['from']} is gone")
    if not Path(job["to"]).is_dir() or filesystem(job["to"])[2] != job["drive"]:
        raise ToolError("The backup drive is not connected")


def note(id, **values):
    path = STORE / f"{id}.status"
    temporary = path.with_suffix(".new")
    temporary.write_text(json.dumps({"at": time.time(), "pid": os.getpid(), **values}))
    temporary.replace(path)


def copy(id, args, doing):
    process = subprocess.Popen(["rsync", "-aHX", "--info=progress2", "--no-inc-recursive", *args],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace")
    os.set_blocking(process.stderr.fileno(), False)
    problems, last, text = "", 0, ""
    while piece := process.stdout.read(200):
        text = (text + piece)[-400:]
        try:
            problems = (problems + (process.stderr.read() or ""))[-4000:]
        except (OSError, TypeError):
            pass
        if (percent := re.findall(r"(\d+)%", text)) and time.monotonic() - last > 1:
            last = time.monotonic()
            note(id, state="running", text=f"{doing} {percent[-1]}%")
    code = process.wait()
    os.set_blocking(process.stderr.fileno(), True)
    return code, (problems + process.stderr.read()).strip()


def backup(job):
    ready(job)
    base = Path(job["to"]) / job["id"]
    base.mkdir(exist_ok=True)
    old, partial = versions(job), base / "unfinished"
    args = ["--delete", "--delete-excluded", "--one-file-system"]
    if job["skip"]:
        args += [f"--exclude={pattern}" for pattern in SKIP]
    if old:
        args.append(f"--link-dest={old[-1]}")
    note(job["id"], state="running", text="Starting")
    code, problems = copy(job["id"], [*args, "--", job["from"].rstrip("/") + "/", f"{partial}/"], "Copying")
    # 24: files vanished while copying, which is normal. 23: some could not be read.
    if code not in (0, 23, 24):
        raise ToolError(problems[-500:] or f"rsync stopped with {code}")
    partial.rename(base / time.strftime("%Y-%m-%d_%H%M%S"))
    if code != 23:
        for path in versions(job)[:-job["keep"]]:
            shutil.rmtree(path)
    note(job["id"], state="partial" if code == 23 else "done",
         text="Some files could not be read" if code == 23 else "", problems=problems[-3000:])


def restore(job, stamp, inside, target):
    source = Path(job["to"]) / job["id"] / stamp / inside
    target = Path(target)
    target.mkdir(parents=True)  # Fails if it exists: a restore never writes over anything.
    code, problems = copy(job["id"], ["--", f"{source}/" if source.is_dir() else str(source), f"{target}/"],
                          "Restoring")
    if code:
        raise ToolError(problems[-500:] or f"rsync stopped with {code}")
    note(job["id"], state="done", text=f"Restored to {target}")


def main():
    what, id, *rest = sys.argv[1:]
    job = config(id)
    lock = open(STORE / f"{id}.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("This backup is already running")
    try:
        backup(job) if what == "run" else restore(job, *rest)
    except (ToolError, OSError) as error:
        note(id, state="failed", text=str(error))
        subprocess.run(["notify-send", "-u", "critical", f"Backup failed: {job['name']}", str(error)], check=False)
        sys.exit(str(error))


if __name__ == "__main__":
    main()
