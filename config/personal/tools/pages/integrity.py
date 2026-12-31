"""File integrity: checksums, and records that show when files change or decay."""

import hashlib
import json
import os
import re
from pathlib import Path

from common import (STATE, ToolError, action, attempt, checkpoint, column, options, place, row, run, short, size,
                    when)

STORE = STATE / "integrity"


def record_of(path):
    return STORE / (hashlib.sha256(os.fsencode(path)).hexdigest()[:24] + ".json")


def sums(path, kinds=("sha256",)):
    totals = [hashlib.new(kind) for kind in kinds]
    with open(path, "rb") as file:
        while piece := file.read(1 << 20):
            for total in totals:
                total.update(piece)
            checkpoint()
    return [total.hexdigest() for total in totals]


def survey(root):
    """Relative path -> [size, changed, checksum]."""
    found = {}
    for folder, folders, files in os.walk(root):
        folders[:] = [f for f in folders if not os.path.ismount(os.path.join(folder, f))]
        for name in files:
            path = os.path.join(folder, name)
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            checkpoint(f"Read {len(found)} files")
            relative = os.path.relpath(path, root)
            try:
                info = os.stat(path)
                found[relative] = [info.st_size, info.st_mtime_ns, sums(path)[0]]
            except OSError:
                found[relative] = [0, 0, "unreadable"]
    return found


def load(opts):
    page = {
        "inputs": [{"id": "path", "label": "File or folder", "value": opts.get("path", ""), "browse": True},
                   {"id": "expected", "label": "Expected checksum", "value": opts.get("expected", "")}],
        "columns": [column("name", "Name"), column("state", "State", 120), column("about", "Details", 330)],
        "actions": {
            "save": action("Save record", "Record the current state of this folder? Later checks compare with it, "
                           "and an earlier record is replaced."),
            "packages": action("Check installed packages"), "open": action("Check now"),
            "forget": action("Forget", "Delete the record for {name}? Your files stay.", True)},
        "toolbar": ["packages"], "filters": [], "rows": [], "activate": ["open"],
    }
    if not opts.get("path"):
        for file in STORE.glob("*.json"):
            try:
                data = json.loads(file.read_text())
            except ValueError:
                continue
            page["rows"].append(row("record:" + file.name, {
                "name": short(data["path"]), "state": "Recorded",
                "about": f"{len(data['files'])} files on {when(file.stat().st_mtime)}"}, None, "", [],
                ["open", "forget"]))
        return {**page, "summary": "Saved records",
                "empty": "Choose a file for its checksums, or a folder to record it and check it later."}
    path = place(opts["path"])
    if path.is_file():
        kinds = ("sha256", "sha512", "blake2b", "sha1", "md5")
        expected = re.sub(r"\s", "", opts.get("expected") or "").lower()
        expected = expected.split(":")[-1]
        values = sums(path, kinds)
        for kind, value in zip(kinds, values):
            match = expected == value
            page["rows"].append(row(f"sum:{kind}:{value}", {"name": value, "state": "Matches" if match else "", "about": kind.upper()},
                                    None, "ok" if match else ""))
        page["columns"] = [column("about", "Kind", 90), column("name", "Checksum"), column("state", "", 80)]
        verdict = "" if not expected else ". It matches" if expected in values else ". IT DOES NOT MATCH"
        return {**page, "summary": f"{path.name}, {size(path.stat().st_size)}{verdict}"}
    page["toolbar"] = ["save", "packages"]
    file = record_of(path)
    if not file.exists():
        return {**page, "empty": "There is no record of this folder yet. Save one now, then check again any time."}
    old, new = json.loads(file.read_text())["files"], survey(path)
    count = {"ok": 0, "changed": 0, "damaged": 0}
    for name in sorted({*old, *new}):
        before, after = old.get(name), new.get(name)
        if not after:
            state, tone, about, tag = "Missing", "warn", f"Was {size(before[0])}", "changed"
        elif not before:
            state, tone, about, tag = "New", "", size(after[0]), "changed"
        elif before[2] == after[2]:
            state, tone, about, tag = "Unchanged", "muted", size(after[0]), "ok"
        elif before[:2] == after[:2]:
            # Edits move the date. Different contents without that point to damage.
            state, tone, about, tag = "Damaged?", "bad", "Contents differ, but size and date do not", "damaged"
        else:
            state, tone, about, tag = "Edited", "warn", f"On {when(after[1] / 1e9)}", "changed"
        count[tag] += 1
        page["rows"].append(row(name, {"name": name, "state": state, "about": about}, None, tone, [tag]))
    page["filters"] = [["", "All"], ["damaged", "Damaged"], ["changed", "Changed"]]
    return {**page, "summary": f"{count['ok']} unchanged, {count['changed']} changed, {count['damaged']} damaged. "
            f"Recorded {when(file.stat().st_mtime)}"}


def detail(id):
    if id.startswith("sum:"):
        _, kind, value = id.split(":")
        return {"lines": [["Kind", kind.upper()]], "text": value}
    return {"lines": [["Name", id.split(":", 1)[1] if id.startswith("record:") else id]]}


def act(name, id, form):
    if name == "save":
        path = place(options().get("path"), "folder")
        files = survey(path)
        STORE.mkdir(parents=True, exist_ok=True)
        temporary = record_of(path).with_suffix(".tmp")
        temporary.write_text(json.dumps({"path": str(path), "files": files}))
        temporary.replace(record_of(path))
        return f"Recorded {len(files)} files"
    if name == "packages":
        checkpoint("Checking every installed file")
        out = attempt("pacman", "-Qkk", timeout=400, ok=None)
        # Settings files are meant to be edited, so they are not reported.
        odd = [line for line in out.splitlines() if "mismatch" in line and "backup file" not in line.lower()]
        return {"message": "Checked", "title": "Installed packages",
                "output": "\n".join(odd) or "Every program file you can read matches its package."}
    file = STORE / Path(id.removeprefix("record:")).name
    if not id.startswith("record:") or not file.exists():
        raise ToolError("That record is gone")
    if name == "open":
        return {"open": {"page": "integrity", "options": {"path": json.loads(file.read_text())["path"]}}}
    if name == "forget":
        file.unlink()
        return "Forgotten"
    raise ToolError("Unknown action")
