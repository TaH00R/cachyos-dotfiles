"""Device manager: hardware, its drivers, and removable drives."""

import json
import re
from pathlib import Path

from common import ToolError, action, column, read, root, row, run, udev

ACTIONS = {
    "off": action("Turn off", "Turn off {name}? It stops working until you turn it on again, "
                  "plug it in again or restart.", True),
    "on": action("Turn on"),
    "mount": action("Open for use"),
    "unmount": action("Unmount"),
    "eject": action("Eject", "Eject {name}? Everything on this drive is unmounted."),
}
# Bridges, memory controllers and similar parts work without a driver.
DRIVERLESS = {"05", "06", "08", "11", "13"}


def flat(items):
    for item in items:
        yield item
        yield from flat(item.get("children") or [])


def drives():
    out = run("lsblk", "-J", "-o",
              "NAME,PATH,TYPE,SIZE,MODEL,RM,HOTPLUG,MOUNTPOINTS,FSTYPE,LABEL,TRAN")
    return json.loads(out)["blockdevices"]


def load(options):
    rows, devices = [], udev()
    interfaces = {}
    for device in devices:
        if device.get("DEVTYPE") == "usb_interface" and device.get("DRIVER"):
            interfaces.setdefault(device["DEVPATH"].rsplit("/", 1)[0], set()).add(device["DRIVER"])

    def add(kind, id, name, category, driver, status, tone="", actions=(), warn=""):
        rows.append(row(id, {"name": name, "kind": category, "driver": driver, "status": status},
                        None, tone, [kind] + (["problem"] if tone in ("warn", "bad") else []),
                        actions, warn=warn))

    for device in devices:
        subsystem, path = device.get("SUBSYSTEM"), device.get("DEVPATH", "")
        maker = device.get("ID_VENDOR_FROM_DATABASE", "")
        if subsystem == "pci":
            category = device.get("ID_PCI_SUBCLASS_FROM_DATABASE") or "Other"
            driver = device.get("DRIVER", "")
            optional = device.get("PCI_CLASS", "").zfill(6)[:2] in DRIVERLESS
            asleep = read(f"/sys{path}/power/runtime_status") == "suspended"
            add("pci", "pci:" + path,
                device.get("ID_MODEL_FROM_DATABASE") or f"{maker} device {device.get('PCI_ID', '')}",
                category, driver or ("not needed" if optional else "none"),
                "Asleep" if asleep else "Working" if driver or optional else "No driver",
                "" if driver or optional else "warn")
        elif device.get("DEVTYPE") == "usb_device":
            hub = device.get("TYPE", "").startswith("9/")
            on = read(f"/sys{path}/authorized", "1") != "0"
            name = (device.get("ID_MODEL_FROM_DATABASE")
                    or device.get("ID_MODEL", "USB device").replace("_", " "))
            drivers = ", ".join(sorted(interfaces.get(path, ())))
            add("usb", "usb:" + path, name, "USB hub" if hub else "USB device",
                drivers or "none", "Working" if on else "Turned off", "" if on else "warn",
                () if hub else ("off",) if on else ("on",),
                "If this is your keyboard, mouse or network adapter, you lose it.")
        elif subsystem == "input" and device.get("NAME"):
            add("input", "input:" + path, device["NAME"].strip('"'), "Input", "", "Working")

    for disk in drives():
        if disk["name"].startswith(("zram", "loop")):
            continue
        for part in flat([disk]):
            mounts = [m for m in part["mountpoints"] if m]
            removable = part["hotplug"] or part["rm"]
            whole = part["type"] == "disk"
            actions = []
            if removable and part["fstype"]:
                actions.append("unmount" if mounts else "mount")
            if removable and whole:
                actions.append("eject")
            add("storage", "disk:" + part["path"],
                (part["model"] or part["label"] or part["name"]).strip() if whole
                else "    " + (part["label"] or part["name"]),
                f"{'Drive' if whole else part['fstype'] or 'Partition'}, {part['size']}",
                part["tran"] or "", f"Mounted at {mounts[0]}" if mounts else
                ("" if whole else "Not mounted"), "", actions)
    return {
        "columns": [column("name", "Device"), column("kind", "Type", 190),
                    column("driver", "Driver", 130), column("status", "Status", 150)],
        "rows": rows, "actions": ACTIONS,
        "filters": [["", "All"], ["usb", "USB"], ["storage", "Storage"], ["pci", "Built in"],
                    ["input", "Input"], ["problem", "Problems"]],
        "summary": f"{len(rows)} devices",
    }


def detail(id):
    kind, path = id.split(":", 1)
    if kind == "disk":
        for part in flat(drives()):
            if part["path"] == path:
                return {"lines": [
                    ["Path", path], ["Size", part["size"]], ["Format", part["fstype"] or "None"],
                    ["Label", part["label"] or "None"], ["Connection", part["tran"] or "Unknown"],
                    ["Removable", "Yes" if part["hotplug"] or part["rm"] else "No"],
                    ["Mounted at", ", ".join(m for m in part["mountpoints"] if m) or "Not mounted"]]}
        raise ToolError("That drive is gone")
    for device in udev():
        if device.get("DEVPATH") == path:
            wanted = [("Maker", "ID_VENDOR_FROM_DATABASE"), ("Model", "ID_MODEL_FROM_DATABASE"),
                      ("Class", "ID_PCI_CLASS_FROM_DATABASE"), ("Driver", "DRIVER"),
                      ("Slot", "PCI_SLOT_NAME"), ("Hardware ID", "PCI_ID"), ("Hardware ID", "PRODUCT"),
                      ("Serial", "ID_SERIAL_SHORT"), ("Path", "DEVPATH")]
            lines = [[label, device[key].strip('"')] for label, key in wanted if device.get(key)]
            power = read(f"/sys{path}/power/runtime_status")
            if power and power != "unsupported":
                lines.append(["Power", power.capitalize()])
            return {"lines": lines}
    raise ToolError("That device is gone")


def act(name, id, form):
    kind, path = id.split(":", 1)
    if name in ("on", "off") and kind == "usb":
        target = Path("/sys" + path)
        if not re.fullmatch(r"/devices/[\w:./-]+/\d+-[\d.]+", path) or ".." in path.split("/") \
                or read(target / "bDeviceClass") in ("", "09"):
            raise ToolError("That device can't be turned off")
        root("tee", str(target / "authorized"), stdin="1" if name == "on" else "0")
        return "Turned on" if name == "on" else "Turned off"
    if kind == "disk":
        part = next((p for p in flat(drives()) if p["path"] == path), None)
        if not part or not (part["hotplug"] or part["rm"]):
            raise ToolError("Only removable drives can be changed here")
        if name == "mount":
            return run("udisksctl", "mount", "-b", path, timeout=120).strip()
        if name == "unmount":
            run("udisksctl", "unmount", "-b", path, timeout=120)
            return "Unmounted"
        if name == "eject":
            for item in flat([part]):
                if any(item["mountpoints"]):
                    run("udisksctl", "unmount", "-b", item["path"], timeout=120)
            run("udisksctl", "power-off", "-b", path, timeout=120)
            return "Safe to unplug"
    raise ToolError("Unknown action")
