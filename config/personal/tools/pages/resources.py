"""Resource monitor: graphs, disks, temperatures and network use."""

import threading
import time
from collections import deque
from pathlib import Path

import psutil

from common import attempt, column, read, row, size

history = {}
previous = {}
lock = threading.Lock()
gpu_cache = {"at": 0, "text": ""}


def card(name, value, detail, amount, top=100):
    points = history.setdefault(name, deque(maxlen=60))
    points.append(round(amount or 0, 2))
    return {"name": name, "value": value, "detail": detail,
            "history": list(points), "top": top or max(max(points), 1)}


def rate(key, count, now):
    before = previous.get(key)
    previous[key] = (count, now)
    return max(0, count - before[0]) / max(now - before[1], 0.1) if before else 0


def nvidia():
    """Name-value pairs for the NVIDIA card, without ever waking it."""
    for device in Path("/sys/bus/pci/devices").iterdir():
        if read(device / "vendor") != "0x10de" or not read(device / "class").startswith("0x03"):
            continue
        if read(device / "power/runtime_status") != "active":
            return ("Asleep", "NVIDIA card, saving power", 0)
        # Each question restarts the card's sleep timer, so ask rarely.
        if time.monotonic() - gpu_cache["at"] > 30:
            gpu_cache["text"] = attempt(
                "nvidia-smi", "--query-gpu=utilization.gpu,memory.used,temperature.gpu",
                "--format=csv,noheader,nounits", timeout=4)
            gpu_cache["at"] = time.monotonic()
        try:
            use, memory, heat = [float(v) for v in gpu_cache["text"].split(",")]
            return (f"{use:.0f}%", f"{size(memory * 1024 ** 2)} used, {heat:.0f}°C", use)
        except ValueError:
            return ("On", "NVIDIA card", 0)
    return None


def load(options):
    with lock:
        now = time.monotonic()
        cores = psutil.cpu_percent(percpu=True)
        cpu = sum(cores) / max(len(cores), 1)
        speed = psutil.cpu_freq()
        memory, swap = psutil.virtual_memory(), psutil.swap_memory()
        disk, net = psutil.disk_io_counters(), psutil.net_io_counters(pernic=True)
        reading = rate("read", disk.read_bytes, now)
        writing = rate("write", disk.write_bytes, now)
        rows, down, up = [], 0, 0

        def add(kind, name, value, detail, percent=None, tone=""):
            rows.append(row(f"{kind}:{len(rows)}:{name}", {"name": name, "value": value, "detail": detail, "bar": ""},
                            {"bar": -1 if percent is None else percent}, tone, [kind]))

        for name, counters in net.items():
            if name == "lo":
                continue
            coming = rate("down" + name, counters.bytes_recv, now)
            going = rate("up" + name, counters.bytes_sent, now)
            if Path(f"/sys/class/net/{name}/device").exists():
                down, up = down + coming, up + going
            add("network", name, f"↓ {size(coming)}/s  ↑ {size(going)}/s",
                f"{size(counters.bytes_recv)} in, {size(counters.bytes_sent)} out since start")

        cards = [
            card("CPU", f"{cpu:.0f}%", f"{speed.current / 1000:.1f} GHz" if speed else "", cpu),
            card("Memory", f"{memory.percent:.0f}%",
                 f"{size(memory.total - memory.available)} of {size(memory.total)}", memory.percent),
            card("Swap", f"{swap.percent:.0f}%", f"{size(swap.used)} of {size(swap.total)}", swap.percent),
            card("Network", f"↓ {size(down)}/s", f"↑ {size(up)}/s", down, None),
            card("Disk", f"{size(reading + writing)}/s",
                 f"{size(reading)}/s read, {size(writing)}/s written", reading + writing, None),
        ]
        if graphics := nvidia():
            cards.append(card("Graphics", *graphics))

        seen = set()
        for part in psutil.disk_partitions():
            if part.device in seen:
                continue
            seen.add(part.device)
            try:
                use = psutil.disk_usage(part.mountpoint)
            except OSError:
                continue
            add("disks", part.mountpoint, f"{size(use.free)} free",
                f"{size(use.used)} of {size(use.total)}, {part.fstype}, {part.device}",
                use.percent, "bad" if use.percent > 95 else "warn" if use.percent > 85 else "")
        for index, use in enumerate(cores):
            add("cores", f"Core {index}", f"{use:.0f}%", "", use)
        for chip, sensors in psutil.sensors_temperatures().items():
            for index, sensor in enumerate(sensors):
                if not sensor.current or sensor.current < 0:
                    continue
                # Some sensors report a nonsense limit when they have none.
                known = sensor.high and sensor.high < 150
                limit = sensor.high if known else 95
                add("heat", f"{chip} {sensor.label or index + 1}", f"{sensor.current:.0f}°C",
                    f"Limit {limit:.0f}°C" if known else "", min(100, sensor.current),
                    "bad" if sensor.current >= limit else "warn" if sensor.current > limit - 10 else "")
        for chip, fans in psutil.sensors_fans().items():
            for index, fan in enumerate(fans):
                add("heat", f"{chip} fan {fan.label or index + 1}", f"{fan.current} rpm", "")

    return {
        "cards": cards, "rows": rows, "actions": {}, "refresh": 1500, "plain": True,
        "columns": [column("name", "Name", 230), column("value", "Now", 210),
                    column("bar", "Use", 150, bar=True), column("detail", "Details")],
        "filters": [["disks", "Disks"], ["heat", "Temperatures"], ["network", "Network"],
                    ["cores", "CPU cores"], ["", "All"]],
    }


def detail(id):
    return {"lines": []}


def act(name, id, form):
    return ""
