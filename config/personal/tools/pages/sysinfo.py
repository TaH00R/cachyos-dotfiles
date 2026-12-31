"""System information."""

import json
import os
import platform
import time
from pathlib import Path

import psutil

from common import ToolError, action, attempt, column, dmi, read, row, run, size, span, udev


def facts():
    release = dict(line.split("=", 1) for line in read("/etc/os-release").splitlines() if "=" in line)
    board = dmi()
    cpu = next((line.split(":", 1)[1].strip() for line in read("/proc/cpuinfo").splitlines()
                if line.startswith("model name")), "Unknown")
    versions = dict(line.split() for line in attempt(
        "pacman", "-Q", "hyprland", "quickshell", "qt6-base", "mesa", "systemd",
        ok=None).splitlines() if len(line.split()) == 2)
    memory = psutil.virtual_memory()

    yield "Computer", "Maker", board["sys_vendor"]
    yield "Computer", "Model", board["product_name"]
    yield "Computer", "Board", board["board_name"]
    yield "Computer", "Firmware", f"{board['bios_version']} ({board['bios_date']})"
    yield "Computer", "Boot mode", "UEFI" if Path("/sys/firmware/efi").exists() else "BIOS"
    yield "System", "Name", platform.node()
    yield "System", "Distribution", release.get("PRETTY_NAME", "Linux").strip('"')
    yield "System", "Kernel", platform.release()
    yield "System", "Running for", span(time.time() - psutil.boot_time())
    yield "System", "Packages", str(len(attempt("pacman", "-Qq").splitlines()))
    yield "System", "systemd", versions.get("systemd", "")
    yield "Processor", "Model", cpu
    yield "Processor", "Cores", f"{psutil.cpu_count(logical=False)} cores, {os.cpu_count()} threads"
    if (speed := psutil.cpu_freq()) and speed.max:
        yield "Processor", "Top speed", f"{speed.max / 1000:.1f} GHz"
    yield "Memory", "Installed", size(memory.total)
    yield "Memory", "Swap", size(psutil.swap_memory().total)
    for device in udev():
        if device.get("SUBSYSTEM") == "pci" and device.get("PCI_CLASS", "").zfill(6).startswith("03"):
            yield "Graphics", device.get("DRIVER", "Card"), device.get("ID_MODEL_FROM_DATABASE", "Unknown")
    yield "Graphics", "Mesa", versions.get("mesa", "")
    yield "Graphics", "NVIDIA driver", read("/sys/module/nvidia/version")
    for disk in sorted(Path("/sys/block").iterdir()):
        if (disk / "device").exists():
            yield "Storage", disk.name, \
                f"{read(disk / 'device/model', 'Drive')}, {size(int(read(disk / 'size', '0')) * 512)}"
    try:
        for screen in json.loads(attempt("hyprctl", "monitors", "-j", default="[]")):
            yield "Display", screen["name"], (f"{screen['width']}×{screen['height']} at "
                                              f"{screen['refreshRate']:.0f} Hz, scale {screen['scale']:.2f}")
    except ValueError:
        pass
    yield "Desktop", "Hyprland", versions.get("hyprland", "")
    yield "Desktop", "Quickshell", versions.get("quickshell", "")
    yield "Desktop", "Qt", versions.get("qt6-base", "")
    yield "Desktop", "Shell", os.environ.get("SHELL", "")
    for name, addresses in psutil.net_if_addrs().items():
        if Path(f"/sys/class/net/{name}/device").exists():
            ip = next((a.address for a in addresses if a.family.name == "AF_INET"), "Not connected")
            yield "Network", name, ip


def load(options):
    rows = [row(f"{group}:{name}", {"group": group, "name": name, "value": value})
            for group, name, value in facts() if value]
    return {
        "columns": [column("group", "Part", 130), column("name", "Name", 170), column("value", "Value")],
        "rows": rows, "actions": {"copy": action("Copy all")}, "toolbar": ["copy"],
        "filters": [], "plain": True, "summary": dmi()["product_name"],
    }


def detail(id):
    return {"lines": []}


def act(name, id, form):
    if name != "copy":
        raise ToolError("Unknown action")
    import subprocess
    # Names and addresses are left out, so this is safe to paste into a bug report.
    text = "\n".join(f"{group} / {label}: {value}" for group, label, value in facts()
                     if value and group != "Network" and (group, label) != ("System", "Name"))
    # wl-copy stays behind to serve the text, so its output must not be waited on.
    subprocess.run(["wl-copy"], input=text, text=True, check=True, timeout=5,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return "Copied, without your computer name or addresses"
