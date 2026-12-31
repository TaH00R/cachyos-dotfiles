"""Disk usage: which folders and files take the space."""

import os
from pathlib import Path

import psutil

from common import (HOME, ToolError, action, changeable, checkpoint, column, options, place, records, row,
                    short, show, size, trash, when)

LARGE = 100 * 1024 ** 2
scan = {"root": None, "folders": {}, "large": []}

ACTIONS = {
    "into": action("Open"), "up": action("Up"), "show": action("Show in files"),
    "duplicates": action("Find duplicates"), "compare": action("Compare with…"),
    "trash": action("Move to trash", "Move {name} to the trash? The space comes back when you empty it.", True),
}


def measure(root):
    folders, large = {}, []
    for item in records("du", "-x0", "-B1", "--", str(root)):
        used, path = item.split("\t", 1)
        folders[path] = int(used)
        checkpoint(f"Measured {len(folders)} folders")
    checkpoint("Looking for large files")
    for item in records("find", str(root), "-xdev", "-type", "f", "-size", f"+{LARGE // 1024}k",
                        "-printf", "%b\t%T@\t%p\\0"):
        blocks, changed, path = item.split("\t", 2)
        large.append((int(blocks) * 512, float(changed), path))
    scan.update(root=root, folders=folders, large=large)


def load(opts):
    if not opts.get("path") and not scan["root"]:
        return {"inputs": [{"id": "path", "label": "Folder", "value": "~", "browse": True}], "rows": [],
                "columns": [], "actions": ACTIONS, "filters": [],
                "empty": "Press Enter to measure your home folder, or choose another. It can take a while."}
    path = place(opts.get("path") or str(scan["root"]), "folder")
    if opts.get("fresh") or str(path) not in scan["folders"]:
        measure(path)
    total = scan["folders"].get(str(path)) or 1
    rows = []

    def add(kind, item, used, folder, changed, name):
        rows.append(row(
            f"{kind}:{item}",
            {"name": name + ("/" if folder else ""), "size": size(used), "bar": "", "changed": when(changed)},
            {"size": used, "bar": used / total * 100, "changed": changed}, "",
            [kind], (["into"] if folder else []) + ["show"] + (["duplicates", "compare"] if folder else [])
            + ["trash"]))

    for entry in os.scandir(path):
        try:
            info = entry.stat(follow_symlinks=False)
        except OSError:
            continue
        folder = entry.is_dir(follow_symlinks=False)
        used = scan["folders"].get(entry.path, 0) if folder else info.st_blocks * 512
        add("here", entry.path, used, folder, info.st_mtime, entry.name)
    for used, changed, item in scan["large"]:
        if item.startswith(f"{str(path).rstrip('/')}/"):
            add("large", item, used, False, changed, os.path.relpath(item, path))
    return {
        "inputs": [{"id": "path", "label": "Folder", "value": short(path), "browse": True}],
        "columns": [column("name", "Name"), column("bar", "Share", 160, bar=True),
                    column("size", "Size", 90, right=True), column("changed", "Changed", 120)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["up"], "order": ["size", True], "activate": ["into", "show"],
        "filters": [["here", "This folder"], ["large", "Files over 100 MB"]],
        "summary": f"{size(total)} here, {size(psutil.disk_usage(path).free)} free on the drive",
    }


def detail(id):
    path = Path(id.split(":", 1)[1])
    return {"lines": [["Path", str(path)]]}


def act(name, id, form):
    if name == "up":
        return {"open": {"page": "usage", "options": {
            "path": str(place(options().get("path") or str(scan["root"] or "~"), "folder").parent)}}}
    path = Path(id.split(":", 1)[1])
    if name == "into":
        return {"open": {"page": "usage", "options": {"path": str(path)}}}
    if name == "duplicates":
        return {"open": {"page": "duplicates", "options": {"path": str(path)}}}
    if name == "compare":
        return {"open": {"page": "compare", "options": {"left": str(path)}}}
    if name == "show":
        show(path)
        return "Shown in your file manager"
    if name == "trash":
        path = changeable(str(path))
        used = scan["folders"].get(str(path)) or path.lstat().st_blocks * 512
        trash(path)
        # Keep the measured sizes right without measuring everything again.
        inside = f"{path}/"
        scan["folders"] = {k: v for k, v in scan["folders"].items() if k != str(path) and not k.startswith(inside)}
        scan["large"] = [f for f in scan["large"] if f[2] != str(path) and not f[2].startswith(inside)]
        for parent in path.parents:
            if str(parent) in scan["folders"]:
                scan["folders"][str(parent)] -= used
        return f"{path.name} is in the trash"
    raise ToolError("Unknown action")
