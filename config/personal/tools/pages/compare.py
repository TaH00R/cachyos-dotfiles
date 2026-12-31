"""Compare two folders and copy what differs."""

import difflib
import os
import shutil
import tempfile
from pathlib import Path

from common import (ToolError, action, changeable, checkpoint, column, options, place, row, short, show, size, trash,
                    when)

HOW = ["Quick: size and date", "Full: read contents"]
SKIP = {".git", "node_modules", "__pycache__", ".venv"}
WHERE = ["Skip code folders", "Everything"]


def survey(root, everything):
    found = {}
    for folder, folders, files in os.walk(root):
        checkpoint(f"Found {len(found)} files")
        folders[:] = [f for f in folders if everything or f not in SKIP]
        links = [f for f in folders if os.path.islink(os.path.join(folder, f))]
        for name in files + links:
            path = os.path.join(folder, name)
            info = os.lstat(path)
            found[os.path.relpath(path, root)] = (info.st_size, info.st_mtime, os.path.islink(path))
    return found


def same(a, b):
    with open(a, "rb") as x, open(b, "rb") as y:
        while True:
            checkpoint()
            one, two = x.read(1 << 20), y.read(1 << 20)
            if one != two:
                return False
            if not one:
                return True


def differ(name, left, right, a, b, full):
    if a[2] or b[2]:
        return a[2] != b[2] or os.readlink(left / name) != os.readlink(right / name)
    if a[0] != b[0]:
        return True
    # Small files are quick to read, so size and date are only trusted for larger ones.
    if not full and a[0] > 65536 and abs(a[1] - b[1]) < 2:
        return False
    try:
        return not same(left / name, right / name)
    except OSError:
        return True


def load(opts):
    how = opts.get("how") if opts.get("how") in HOW else HOW[0]
    where = opts.get("where") if opts.get("where") in WHERE else WHERE[0]
    page = {
        "inputs": [{"id": "left", "label": "Left folder", "value": opts.get("left", ""), "browse": True},
                   {"id": "right", "label": "Right folder", "value": opts.get("right", ""), "browse": True}],
        "selects": [{"id": "how", "options": HOW, "value": how}, {"id": "where", "options": WHERE, "value": where}],
        "columns": [column("name", "File"), column("state", "State", 130), column("left", "Left", 180),
                    column("right", "Right", 180)],
        "actions": {
            "right": action("Copy to right →", "Copy {name} to the right folder? A different file there goes to the trash."),
            "left": action("← Copy to left", "Copy {name} to the left folder? A different file there goes to the trash."),
            "show": action("Show in files")},
        "filters": [["diff", "Differences"], ["left", "Only left"], ["right", "Only right"], ["", "All"]], "rows": []}
    if not opts.get("left") or not opts.get("right"):
        return {**page, "empty": "Choose two folders to compare."}
    left, right = place(opts["left"], "folder"), place(opts["right"], "folder")
    if left == right:
        raise ToolError("Those are the same folder")
    first, second = survey(left, where == WHERE[1]), survey(right, where == WHERE[1])
    names, count = sorted({*first, *second}), {"diff": 0, "left": 0, "right": 0, "same": 0}
    for index, name in enumerate(names):
        checkpoint(f"Compared {index} of {len(names)}")
        a, b = first.get(name), second.get(name)
        if a and b:
            tag = "diff" if differ(name, left, right, a, b, how == HOW[1]) else "same"
        else:
            tag = "left" if a else "right"
        count[tag] += 1
        newer = " (left is newer)" if tag == "diff" and a[1] > b[1] + 2 else \
            " (right is newer)" if tag == "diff" and b[1] > a[1] + 2 else ""
        page["rows"].append(row(
            name, {"name": name, "state": {"diff": "Different", "left": "Only left", "right": "Only right",
                                           "same": "Same"}[tag],
                   "left": f"{size(a[0])}, {when(a[1])}" if a else "", "right": f"{size(b[0])}, {when(b[1])}" if b else ""},
            None, {"diff": "warn", "same": "muted"}.get(tag, ""), ["diff", tag] if tag in ("left", "right") else [tag],
            (["right"] if a and tag != "same" else []) + (["left"] if b and tag != "same" else []) + ["show"],
            {"note": newer}))
    page.update(summary=f"{count['diff']} different, {count['left']} only left, {count['right']} only right, "
                f"{count['same']} the same", empty="No differences")
    page["inputs"][0]["value"], page["inputs"][1]["value"] = short(left), short(right)
    return page


def sides():
    return place(options().get("left"), "folder"), place(options().get("right"), "folder")


def detail(id):
    left, right = (side / id for side in sides())
    lines = [[label, f"{path}"] for label, path in (("Left", left), ("Right", right)) if os.path.lexists(path)]
    if len(lines) < 2 or left.is_symlink() or right.is_symlink():
        return {"lines": lines}
    if max(left.stat().st_size, right.stat().st_size) > 1 << 20:
        return {"lines": lines, "text": "Too large to show the differences"}
    try:
        a, b = left.read_text().splitlines(), right.read_text().splitlines()
    except (UnicodeDecodeError, OSError):
        return {"lines": lines, "text": "Not a text file"}
    text = "\n".join(list(difflib.unified_diff(a, b, "left", "right", lineterm="", n=2))[:400])
    return {"lines": lines, "text": text or "The contents are the same"}


def act(name, id, form):
    left, right = sides()
    if name == "show":
        show(left / id if os.path.lexists(left / id) else right / id)
        return "Shown in your file manager"
    if name not in ("left", "right") or os.path.isabs(id) or ".." in Path(id).parts:
        raise ToolError("Unknown action")
    source, base = (left, right) if name == "right" else (right, left)
    source, target = source / id, base / id
    if not os.path.lexists(source):
        raise ToolError("That file is gone. Refresh and try again.")
    if base not in Path(os.path.realpath(target.parent)).parents and Path(os.path.realpath(target.parent)) != base:
        raise ToolError("A link in that folder leads somewhere else")
    target.parent.mkdir(parents=True, exist_ok=True)
    # The copy is complete before the old file moves away.
    folder = tempfile.mkdtemp(prefix=".copy-", dir=target.parent)
    try:
        fresh = Path(folder, target.name)
        shutil.copy2(source, fresh, follow_symlinks=False)
        if os.path.lexists(target):
            trash(changeable(str(target)))
        fresh.rename(target)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return "Copied"
