"""Task manager: running programs."""

import json
import os
import signal
import threading
import time

import psutil

from common import ToolError, action, attempt, column, root, row, size, span, when

ACTIONS = {
    "end": action("End", "Ask {name} to quit? Unsaved work may be lost."),
    "kill": action("Force quit", "Force {name} to stop right now? Unsaved work is lost.", True),
    "pause": action("Pause", "Freeze {name} until you resume it?"),
    "resume": action("Resume"),
    "lower": action("Lower priority"),
    "normal": action("Normal priority"),
}
SIGNALS = {"end": signal.SIGTERM, "kill": signal.SIGKILL,
           "pause": signal.SIGSTOP, "resume": signal.SIGCONT}
# Ending one of these ends the session, or breaks the desktop until it restarts.
VITAL = {"Hyprland", "systemd", "uwsm", "dbus-broker", "dbus-daemon", "dbus-broker-launch",
         "systemd-logind", "Xwayland", "pipewire", "wireplumber"}

lock = threading.Lock()


def windows():
    try:
        return {w["pid"]: w["class"] for w in json.loads(attempt("hyprctl", "clients", "-j"))}
    except ValueError:
        return {}


def load(options):
    shown, me, cores = windows(), os.getuid(), os.cpu_count() or 1
    rows, total = [], 0
    fields = ["pid", "name", "username", "uids", "memory_info", "status", "create_time", "nice"]
    with lock:  # psutil measures CPU use since the previous call.
        for process in psutil.process_iter(fields):
            info = process.info
            if not info["memory_info"] or info["pid"] == os.getpid():
                continue
            total += 1
            try:
                cpu = process.cpu_percent() / cores
            except psutil.Error:
                continue
            memory = max(0, info["memory_info"].rss - info["memory_info"].shared)
            mine = bool(info["uids"]) and info["uids"].real == me
            kernel = info["memory_info"].rss == 0
            tags = (["apps"] if info["pid"] in shown else []) + (["mine"] if mine else ["system"])
            paused = info["status"] == psutil.STATUS_STOPPED
            actions = [] if kernel or info["pid"] == 1 else [
                "end", "kill", "resume" if paused else "pause",
                "normal" if (info["nice"] or 0) > 0 else "lower"]
            name = info["name"] or "?"
            rows.append(row(
                f"{info['pid']}:{info['create_time']}",
                {"name": name, "pid": str(info["pid"]), "user": info["username"] or "?",
                 "cpu": f"{cpu:.1f}%", "memory": size(memory),
                 "status": "Paused" if paused else ""},
                {"cpu": cpu, "memory": memory, "pid": info["pid"]},
                "warn" if paused or cpu > 50 else "", tags, actions,
                warn="Your desktop depends on this: ending it can close your session."
                if name in VITAL else ""))
    return {
        "columns": [column("name", "Name"), column("status", "", 60), column("pid", "PID", 70, right=True),
                    column("user", "User", 100), column("cpu", "CPU", 70, right=True),
                    column("memory", "Memory", 90, right=True)],
        "rows": rows, "actions": ACTIONS, "order": ["memory", True], "refresh": 2500,
        "filters": [["mine", "Mine"], ["apps", "Windows"], ["system", "System"], ["", "All"]],
        "summary": f"{total} processes, load {os.getloadavg()[0]:.1f}",
    }


def find(id):
    pid, started = id.split(":")
    try:
        process = psutil.Process(int(pid))
        if process.create_time() == float(started):
            return process
    except psutil.Error:
        pass
    raise ToolError("That process has already ended")


def detail(id):
    process = find(id)

    def ask(read):
        try:
            return str(read())
        except (psutil.Error, OSError):
            return "Not available"

    swap = "0"
    try:
        for line in open(f"/proc/{process.pid}/status"):
            if line.startswith("VmSwap:"):
                swap = line.split()[1]
    except OSError:
        pass
    return {"lines": [
        ["Program", ask(process.exe)],
        ["Started by", ask(lambda: process.parent().name())],
        ["Running for", span(time.time() - process.create_time())],
        ["Since", when(process.create_time())],
        ["Threads", ask(process.num_threads)],
        ["Priority", ask(process.nice)],
        ["In swap", size(int(swap) * 1024)],
        ["Folder", ask(process.cwd)],
    ], "text": ask(lambda: " ".join(process.cmdline()))}


def act(name, id, form):
    process = find(id)
    if process.pid in (1, os.getpid()):
        raise ToolError("That process can't be changed here")
    label = process.name()
    if name in SIGNALS:
        chosen = SIGNALS[name]
        try:
            # The handle keeps pointing at this process even if its number is reused.
            handle = os.pidfd_open(process.pid)
            try:
                find(id)
                signal.pidfd_send_signal(handle, chosen)
            finally:
                os.close(handle)
        except ProcessLookupError:
            raise ToolError("That process has already ended") from None
        except PermissionError:
            root("kill", "-s", chosen.name[3:], str(process.pid))
        return {"end": "Asked {} to quit", "kill": "Stopped {}",
                "pause": "Paused {}", "resume": "Resumed {}"}[name].format(label)
    if name in ("lower", "normal"):
        nice = 10 if name == "lower" else 0
        try:
            process.nice(nice)
        except psutil.AccessDenied:
            root("renice", "-n", str(nice), "-p", str(process.pid))
        return f"Priority changed for {label}"
    raise ToolError("Unknown action")
