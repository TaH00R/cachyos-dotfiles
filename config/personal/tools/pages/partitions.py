"""Disks and partitions, changed through UDisks, which refuses anything in use."""

import json
import re
import shutil

from common import (ToolError, action, checkpoint, column, field, must_type, one_line, row, run, size, typed)

BUS = "org.freedesktop.UDisks2"
FORMATS = {"ext4": "mkfs.ext4", "btrfs": "mkfs.btrfs", "xfs": "mkfs.xfs", "exfat": "mkfs.exfat",
           "vfat": "mkfs.vfat", "ntfs": "mkfs.ntfs"}
SYSTEM = {"/", "/boot", "/boot/efi", "/efi", "/home", "/usr", "/var", "[SWAP]"}
EFI = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
MB = 1024 ** 2


def formats():
    return [name for name, tool in FORMATS.items() if shutil.which(tool)]


def new_form():
    return [field("format", "Format", options=formats(), value=formats()[0]), field("label", "Name", "Backup")]


def disks():
    out = json.loads(run("lsblk", "-b", "-J", "-o", "NAME,PATH,TYPE,SIZE,START,FSTYPE,LABEL,MOUNTPOINTS,MODEL,"
                         "RM,HOTPLUG,TRAN,PTTYPE,PARTTYPE,PARTTYPENAME,FSUSED,UUID,RO"))["blockdevices"]
    return [d for d in out if d["type"] in ("disk", "loop") and d["size"] and not d["name"].startswith("zram")]


def flat(item):
    yield item
    for child in item.get("children") or []:
        yield from flat(child)


def mounts(item):
    return [m for part in flat(item) for m in sorted(filter(None, part["mountpoints"]), key=len)]


def gaps(disk):
    """Unused stretches of a disk, as (start, length) in bytes."""
    parts = sorted((c["start"] * 512, c["size"]) for c in disk.get("children") or [] if c["start"] is not None)
    if disk["pttype"] not in ("gpt", "dos") or len(parts) >= 4 and disk["pttype"] == "dos":
        return
    at = MB
    for start, length in [*parts, (disk["size"] - MB, 0)]:
        if start - at >= 8 * MB:
            yield at, start - at
        at = max(at, -(-(start + length) // MB) * MB)


def load(opts):
    rows = []
    for disk in disks():
        used, vital = mounts(disk), bool(set(mounts(disk)) & SYSTEM)
        rows.append(row(
            "disk:" + disk["path"],
            {"name": (disk["model"] or disk["name"]).strip(), "device": disk["path"], "size": size(disk["size"]),
             "format": {"gpt": "GPT", "dos": "MBR"}.get(disk["pttype"], disk["fstype"] or "Empty"),
             "state": "System drive" if vital else "Removable" if disk["hotplug"] or disk["rm"] else "", "bar": ""},
            {"bar": -1}, "ok" if vital else "", ["disk"],
            [] if used or vital or disk["ro"] else ["table"],
            warn=f"All {len(disk.get('children') or [])} partitions on this drive are erased."))
        for part in disk.get("children") or []:
            held = [m for m in mounts(part)]
            actions = []
            if part["fstype"] and not held:
                actions += ["mount", "check", "label"]
            elif held and not set(held) & SYSTEM and not vital:
                actions.append("unmount")
            if not held and not vital and not disk["ro"]:
                actions += ["format", "delete"]
            warn = f"It holds {part['fstype'] or 'unknown data'}" \
                + (f" named {part['label']}" if part["label"] else "") + f", {size(part['size'])}. There is no undo."
            if part["parttype"] == EFI:
                warn += " Another system, such as Windows, may start from it."
            full = int(part["fsused"]) / part["size"] * 100 if part["fsused"] else -1
            rows.append(row(
                "part:" + part["path"],
                {"name": "    " + (part["label"] or part["parttypename"] or part["name"]), "device": part["path"],
                 "size": size(part["size"]), "format": part["fstype"] or "None",
                 "state": f"At {held[0]}" if held else "Not mounted", "bar": ""},
                {"bar": full}, "bad" if full > 95 else "warn" if full > 85 else "" if held else "muted",
                ["part"], actions, {"label": part["label"] or "", "short": part["name"]}, warn))
        for start, length in gaps(disk):
            rows.append(row(
                f"free:{disk['path']}:{start}:{length}",
                {"name": "    Free space", "device": disk["path"], "size": size(length), "format": "",
                 "state": "Unused", "bar": ""}, {"bar": -1}, "muted", ["free"],
                [] if disk["ro"] else ["create"]))
    return {
        "columns": [column("name", "Name"), column("device", "Device", 130), column("size", "Size", 80, right=True),
                    column("format", "Format", 70), column("bar", "Full", 90, bar=True),
                    column("state", "State", 150)],
        "rows": rows, "filters": [],
        "actions": {
            "mount": action("Mount"), "unmount": action("Unmount"), "check": action("Check for errors"),
            "label": action("Rename", form=[field("label", "Name")]),
            "create": action("New partition", form=[*new_form(), field("size", "Size in GB", "Empty uses it all")]),
            "format": action("Format", "Erase everything on {name}?", True, [*new_form(), must_type("{short}")]),
            "delete": action("Delete", "Delete {name} and everything on it?", True, [must_type("{short}")]),
            "table": action("Erase drive", "Erase {name} and start with an empty partition table?", True,
                            [must_type("ERASE")])},
        "summary": "Drives in use, and the drive you started from, can't be erased",
    }


def find(path):
    for disk in disks():
        for item in flat(disk):
            if item["path"] == path:
                return disk, item
    raise ToolError("That drive is gone. Refresh and try again.")


def detail(id):
    kind, rest = id.split(":", 1)
    if kind == "free":
        return {"lines": [["Drive", rest.split(":")[0]], ["Size", size(int(rest.split(":")[2]))]]}
    disk, item = find(rest)
    return {"lines": [[a, str(b)] for a, b in (
        ("Device", item["path"]), ("Exact size", f"{item['size']:,} bytes"), ("Type", item["parttypename"]),
        ("ID", item["uuid"]), ("Connection", disk["tran"]), ("Mounted at", ", ".join(mounts(item))),
        ("Read only", "Yes" if item["ro"] else "No")) if b]}


def call(name, interface, method, *args):
    object_ = "/org/freedesktop/UDisks2/block_devices/" + re.sub(
        r"[^A-Za-z0-9]", lambda m: f"_{ord(m[0]):02x}", name)
    return run("busctl", "call", "--timeout=900", BUS, object_, f"{BUS}.{interface}", method, *args, timeout=920)


def format_options(form):
    kind, label = form.get("format"), (form.get("label") or "").strip()
    if kind not in formats():
        raise ToolError("Choose a format from the list")
    if label:
        one_line(label, "Name")
        limit = {"vfat": 11, "exfat": 15, "ext4": 16, "xfs": 12}.get(kind, 32)
        if len(label.encode()) > limit:
            raise ToolError(f"A {kind} name can have at most {limit} characters")
    found = ["update-partition-type", "b", "true"]
    count = 1
    if label:
        found, count = [*found, "label", "s", label], count + 1
    if kind in ("ext4", "btrfs", "xfs"):  # So that you, not root, can write to it.
        found, count = [*found, "take-ownership", "b", "true"], count + 1
    return kind, [str(count), *found]


def act(name, id, form):
    kind, rest = id.split(":", 1)
    if kind == "free" and name == "create":
        path, start, length = rest.rsplit(":", 2)
        disk, _ = find(path)
        if (int(start), int(length)) not in list(gaps(disk)):
            raise ToolError("The free space has changed. Refresh and try again.")
        wanted = int(length)
        if text := (form.get("size") or "").strip():
            try:
                wanted = int(float(text.replace(",", ".")) * 1024 ** 3) // MB * MB
            except ValueError:
                raise ToolError("Give the size as a number") from None
            if not 8 * MB <= wanted <= int(length):
                raise ToolError(f"Choose a size up to {size(int(length))}")
        format_, extra = format_options(form)
        checkpoint("Creating the partition")
        call(disk["name"], "PartitionTable", "CreatePartitionAndFormat", "ttssa{sv}sa{sv}",
             start, str(wanted), "", "", "0", format_, *extra)
        return "The partition is ready"

    disk, item = find(rest)
    offered = next((r["actions"] for r in load({})["rows"] if r["id"] == id), [])
    if name not in offered:
        raise ToolError("That can't be done while it is in use, or on the system drive")
    if name == "mount":
        return run("udisksctl", "mount", "-b", item["path"], timeout=120).strip()
    if name == "unmount":
        run("udisksctl", "unmount", "-b", item["path"], timeout=120)
        return "Unmounted"
    if name == "check":
        good = "true" in call(item["name"], "Filesystem", "Check", "a{sv}", "0")
        return {"message": "No errors found" if good else "Errors found: back up this partition, then repair it"}
    if name == "label":
        call(item["name"], "Filesystem", "SetLabel", "sa{sv}", (form.get("label") or "").strip(), "0")
        return "Renamed"
    if name == "format":
        typed(form, item["name"])
        format_, extra = format_options(form)
        call(item["name"], "Block", "Format", "sa{sv}", format_, *extra)
        return "Formatted"
    if name == "delete":
        typed(form, item["name"])
        call(item["name"], "Partition", "Delete", "a{sv}", "0")
        return "Deleted"
    if name == "table":
        typed(form, "ERASE")
        call(item["name"], "Block", "Format", "sa{sv}", "gpt", "0")
        return "Erased. Select its free space to add a partition."
    raise ToolError("Unknown action")
