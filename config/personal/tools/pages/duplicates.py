"""Duplicate files: same size first, then same contents."""

import hashlib
import os
from collections import defaultdict
from pathlib import Path

from common import (ToolError, action, changeable, checkpoint, column, options, place, row, short, show, size,
                    trash, when)

SIZES = {"Over 1 MB": 1 << 20, "Over 100 KB": 100 << 10, "Over 50 MB": 50 << 20, "Any size": 1}
SKIP = {"node_modules", "__pycache__", "venv", "target", "site-packages"}
WHERE = ["Skip hidden and code folders", "Look everywhere"]
found = {"key": None, "sets": []}


def digest(path, ends=False):
    """A fingerprint of a file, or of just its two ends."""
    total = hashlib.blake2b(digest_size=20)
    with open(path, "rb") as file:
        if ends:
            total.update(file.read(65536))
            file.seek(max(0, os.fstat(file.fileno()).st_size - 65536))
            total.update(file.read(65536))
        else:
            while piece := file.read(1 << 20):
                total.update(piece)
                checkpoint()
    return total.digest()


def split(paths, ends):
    groups = defaultdict(list)
    for path in paths:
        try:
            groups[digest(path, ends)].append(path)
        except OSError:
            continue
    return [g for g in groups.values() if len(g) > 1]


def search(root, least, everywhere):
    sizes, seen, count = defaultdict(list), set(), 0
    device = root.stat().st_dev
    for folder, folders, files in os.walk(root):
        checkpoint(f"Looked at {count} files")
        folders[:] = [f for f in folders if everywhere or not (f.startswith(".") or f in SKIP)]
        folders[:] = [f for f in folders if not os.path.ismount(os.path.join(folder, f))]
        for name in files:
            if not everywhere and name.startswith("."):
                continue
            path = os.path.join(folder, name)
            try:
                info = os.lstat(path)
            except OSError:
                continue
            count += 1
            # Two names for one file on disk are not a copy: they take no extra space.
            if os.path.isfile(path) and not os.path.islink(path) and info.st_size >= least \
                    and (info.st_dev, info.st_ino) not in seen:
                seen.add((info.st_dev, info.st_ino))
                sizes[info.st_size].append(path)
    sets = []
    likely = sorted(((s, g) for s, p in sizes.items() if len(p) > 1 for g in split(p, True)), reverse=True)
    for index, (length, group) in enumerate(likely):
        checkpoint(f"Comparing contents: {index + 1} of {len(likely)}")
        sets += [(length, sorted(g, key=lambda p: (os.path.getmtime(p), len(p))))
                 for g in (split(group, False) if length > 131072 else [group])]
    return sorted(sets, key=lambda s: -s[0] * (len(s[1]) - 1))


def load(opts):
    least = opts.get("least") if opts.get("least") in SIZES else "Over 1 MB"
    where = opts.get("where") if opts.get("where") in WHERE else WHERE[0]
    page = {
        "inputs": [{"id": "path", "label": "Folder", "value": opts.get("path", ""), "browse": True}],
        "selects": [{"id": "least", "options": list(SIZES), "value": least},
                    {"id": "where", "options": WHERE, "value": where}],
        "columns": [column("set", "Set", 45, right=True), column("name", "File", 220), column("folder", "Folder"),
                    column("size", "Size", 80, right=True), column("changed", "Changed", 120)],
        "actions": {
            "keep": action("Keep only this one", "Move every other copy of {name} to the trash?", True),
            "trash": action("Trash this copy", "Move this copy of {name} to the trash?"),
            "show": action("Show in files")},
        "filters": [["", "All"], ["extra", "Extra copies"]], "rows": [],
    }
    if not opts.get("path"):
        return {**page, "empty": "Choose a folder and press Enter to look for files with the same contents."}
    root = place(opts["path"], "folder")
    key = (root, least, where)
    if opts.get("fresh") or found["key"] != key:
        found.update(key=key, sets=search(root, SIZES[least], where == WHERE[1]))
    waste = 0
    for number, (length, paths) in enumerate(found["sets"], 1):
        waste += length * (len(paths) - 1)
        for index, path in enumerate(paths):
            page["rows"].append(row(
                path, {"set": str(number), "name": os.path.basename(path), "folder": short(os.path.dirname(path)),
                       "size": size(length), "changed": when(os.path.getmtime(path)) if os.path.exists(path) else ""},
                {"set": number, "size": length}, "" if index == 0 else "muted",
                ["extra"] if index else [], ["keep", "trash", "show"]))
    page.update(summary=f"{len(found['sets'])} sets, {size(waste)} in extra copies", empty="No duplicates here")
    page["inputs"][0]["value"] = short(root)
    return page


def detail(id):
    group = next((s for s in found["sets"] if id in s[1]), None)
    if not group:
        raise ToolError("That file is no longer in the list")
    return {"lines": [["Path", id], ["Copies", str(len(group[1]))]], "text": "\n".join(short(p) for p in group[1])}


def act(name, id, form):
    if name == "show":
        show(id)
        return "Shown in your file manager"
    group = next((s for s in found["sets"] if id in s[1]), None)
    if not group:
        raise ToolError("That file is no longer in the list")
    others = [p for p in group[1] if p != id]
    # Files can change after the search, so contents are read again before anything goes.
    mark = digest(id)
    if name == "keep":
        gone = 0
        for path in others:
            if os.path.isfile(path) and not os.path.samefile(path, id) and digest(path) == mark:
                trash(changeable(path))
                gone += 1
            group[1].remove(path)
        message = f"Moved {gone} copies to the trash"
    elif name == "trash":
        if not any(os.path.isfile(p) and not os.path.samefile(p, id) and digest(p) == mark for p in others):
            raise ToolError("This is the only copy left with these contents")
        trash(changeable(id))
        group[1].remove(id)
        message = "Moved to the trash"
    else:
        raise ToolError("Unknown action")
    found["sets"] = [s for s in found["sets"] if len(s[1]) > 1]
    return message
