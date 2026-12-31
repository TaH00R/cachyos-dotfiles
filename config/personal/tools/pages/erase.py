"""Secure eraser, honest about what overwriting can do on this drive."""

import os
import secrets
import stat
from pathlib import Path

from common import (ToolError, action, changeable, checkpoint, column, filesystem, must_type, place, read, row, short,
                    size, typed)
from pages import partitions

ACTIONS = {
    "erase": action("Erase for good", "Overwrite and delete {name}? It does not go to the trash.", True, [must_type()]),
    "into": action("Open"),
    "wipe": action("Wipe drive", "Overwrite the whole drive {name} with zeros? This can take hours.", True,
                   [must_type("ERASE")]),
}


def strength(path):
    """(tone, short answer, explanation) for overwriting a file here."""
    kind, device, _ = filesystem(path)
    name = os.path.basename(device.split("[")[0])
    base = Path("/sys/class/block") / name
    disk = base if (base / "queue").exists() else base.resolve().parent
    if kind == "tmpfs":
        return "ok", "Works", "This folder is in memory and is gone after a restart anyway."
    if kind in ("btrfs", "zfs", "bcachefs"):
        return "bad", "Weak here", ("btrfs writes new data to a new place, so the old contents stay on the drive "
                                    "until they are reused, and in snapshots. Only full-disk encryption, or wiping "
                                    "the whole drive, is certain.")
    if read(disk / "queue/rotational") == "0":
        return "warn", "Likely", ("Flash drives may keep old copies in spare blocks. Normal recovery tools won't find "
                                  "the file, but a laboratory might.")
    return "ok", "Works", "Overwriting replaces the contents in place on this drive."


def load(opts):
    page = {
        "inputs": [{"id": "path", "label": "File or folder", "value": opts.get("path", ""), "browse": True}],
        "columns": [column("name", "Name"), column("size", "Size", 90, right=True), column("kind", "Type", 100),
                    column("state", "Overwriting", 100)],
        "actions": ACTIONS, "filters": [["file", "Files"], ["drive", "Removable drives"]], "rows": [],
        "activate": ["into"], "empty": "Choose the folder that holds what you want to erase."}
    if opts.get("path"):
        path = place(opts["path"])
        tone, state, why = strength(path)
        for item in sorted(path.iterdir()) if path.is_dir() else [path]:
            folder = item.is_dir() and not item.is_symlink()
            used = item.lstat().st_size
            page["rows"].append(row(
                str(item), {"name": item.name, "size": "" if folder else size(used),
                            "kind": "Link" if item.is_symlink() else "Folder" if folder else "File", "state": state},
                {"size": used}, tone, ["file"], (["into"] if folder else []) + ["erase"], warn=why))
        page.update(summary=why, empty="This folder is empty")
    for disk in partitions.disks():
        if (disk["hotplug"] or disk["rm"]) and not disk["ro"]:
            page["rows"].append(row(
                "drive:" + disk["path"],
                {"name": (disk["model"] or disk["name"]).strip(), "size": size(disk["size"]), "kind": "Drive",
                 "state": "In use" if partitions.mounts(disk) else "Works"}, {"size": disk["size"]}, "", ["drive"],
                [] if partitions.mounts(disk) else ["wipe"], warn=f"Everything on {disk['path']} is lost."))
    return page


def detail(id):
    if id.startswith("drive:"):
        return {"lines": [["Device", id[6:]]], "text": "Unmount it first, on the Partitions page."}
    _, state, why = strength(Path(id).parent)
    return {"lines": [["Path", id], ["Overwriting", state]], "text": why}


def destroy(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        path.unlink()  # A link or device: never follow it to what it points at.
        return
    if info.st_nlink > 1:
        raise ToolError(f"{path.name} has another name elsewhere; erasing it would destroy that one too")
    handle = os.open(path, os.O_WRONLY | os.O_NOFOLLOW)
    try:
        left = -(-info.st_size // 4096) * 4096
        while left > 0:
            checkpoint(f"Overwriting {path.name}, {size(left)} left")
            left -= os.write(handle, secrets.token_bytes(min(left, 1 << 20)))
        os.fsync(handle)
        os.ftruncate(handle, 0)
        os.fsync(handle)
    finally:
        os.close(handle)
    blank = path.with_name(secrets.token_hex(8))  # Hides the name too.
    path.rename(blank)
    blank.unlink()


def act(name, id, form):
    if name == "into":
        return {"open": {"page": "erase", "options": {"path": id}}}
    if name == "wipe" and id.startswith("drive:"):
        typed(form, "ERASE")
        disk, _ = partitions.find(id[6:])
        if not (disk["hotplug"] or disk["rm"]) or partitions.mounts(disk):
            raise ToolError("Only a removable drive that is not in use can be wiped")
        partitions.call(disk["name"], "Block", "Format", "sa{sv}", "empty", "1", "erase", "s", "zero")
        return "Wiped"
    if name == "erase":
        path = changeable(id)
        typed(form, path.name)
        count = 0
        if path.is_dir() and not path.is_symlink():
            device = path.stat().st_dev
            tree = list(os.walk(path, topdown=False))
            if any(os.lstat(folder).st_dev != device for folder, *_ in tree):
                raise ToolError("Another drive is mounted inside that folder")
            for folder, folders, files in tree:
                for item in files + [f for f in folders if os.path.islink(os.path.join(folder, f))]:
                    destroy(Path(folder, item))
                    count += 1
                os.rmdir(folder)
        else:
            destroy(path)
            count = 1
        return f"Erased {count} files"
    raise ToolError("Unknown action")
