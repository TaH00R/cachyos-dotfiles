"""Helpers shared by the system tools."""

import functools
import os
import re
import shlex
import subprocess
import threading
import time
from pathlib import Path

HOME = Path.home()
USER = os.environ.get("USER") or HOME.name


STATE = Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local/state") / "personal/tools"
job = threading.local()  # What this thread is answering: set by server.py.


class ToolError(Exception):
    """A problem to show to the person using the tool."""


def checkpoint(text=""):
    """Call often in long work: stops it when asked to, and shows progress."""
    if (stop := getattr(job, "stop", None)) and stop.is_set():
        raise ToolError("Stopped")
    if text and time.monotonic() - getattr(job, "told", 0) > 0.3 and hasattr(job, "say"):
        job.told = time.monotonic()
        job.say(text)


def options():
    """What is filled in on the page that sent an action."""
    return getattr(job, "options", None) or {}


def records(*args, end=b"\0"):
    """The output of a long command, piece by piece. It ends early when stopped."""
    with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        try:
            rest = b""
            while piece := process.stdout.read1(1 << 16):
                checkpoint()
                *whole, rest = (rest + piece).split(end)
                for item in whole:
                    yield os.fsdecode(item)
        finally:
            process.kill()


def run(*args, timeout=15, stdin=None, ok=(0,)):
    """Run a command and return its output, or raise ToolError."""
    env = {**os.environ, "LC_ALL": "C.UTF-8", "SYSTEMD_COLORS": "0", "SYSTEMD_PAGER": ""}
    try:
        done = subprocess.run(
            args, capture_output=True, text=True, errors="replace",
            timeout=timeout, env=env,
            **({"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}),
        )
    except FileNotFoundError:
        raise ToolError(f"{args[0]} is not installed") from None
    except subprocess.TimeoutExpired:
        raise ToolError(f"{args[0]} took too long to answer") from None
    if ok is not None and done.returncode not in ok:
        if args[0] == "pkexec" and done.returncode in (126, 127):
            raise ToolError("Cancelled: the password was not given")
        raise ToolError((done.stderr or done.stdout).strip()[-600:] or f"{args[0]} failed")
    return done.stdout


def attempt(*args, default="", **options):
    """Like run, but gives a default when the command fails."""
    try:
        return run(*args, **options)
    except ToolError:
        return default


def root(*args, stdin=None, ok=(0,)):
    """Run one command as root; the desktop asks for the password."""
    return run("pkexec", *args, stdin=stdin, ok=ok, timeout=180)


def terminal(title, *command):
    """Run a command in a terminal that stays open to show the result."""
    script = shlex.join(command) + '; code=$?; echo; ' \
        '[ $code = 0 ] && echo "Finished." || echo "Stopped with an error ($code)."; ' \
        'printf "Press Enter to close. "; read -r _'
    launch("kitty", "--title", title, "sh", "-c", script)


def launch(*args):
    try:
        subprocess.Popen(args, start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as error:
        raise ToolError(f"Could not open {args[0]}: {error.strerror}") from None


def edit(path):
    """Open a file in the editor, the same one `dots edit` uses."""
    launch(*shlex.split(os.environ.get("VISUAL") or "code"), str(path))


def read(path, default=""):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return default


def size(count):
    count = float(count or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if count < 1024 or unit == "TB":
            return f"{count:.0f} {unit}" if unit in "BKB" or count >= 100 else f"{count:.1f} {unit}"
        count /= 1024


def span(seconds):
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    minutes, hours, days = seconds // 60, seconds // 3600, seconds // 86400
    if minutes < 60:
        return f"{minutes}m"
    if hours < 24:
        return f"{hours}h {minutes % 60}m"
    return f"{days}d {hours % 24}h"


def when(stamp):
    return time.strftime("%d %b %H:%M", time.localtime(stamp))


def one_line(text, name):
    text = (text or "").strip()
    if not text:
        raise ToolError(f"{name} is empty")
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        raise ToolError(f"{name} must be a single line")
    return text


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "item"


def row(id, cells, sort=None, tone="", tags=(), actions=(), values=None, warn=""):
    """One table row. `warn` is added to every confirmation for this row."""
    return {"id": id, "cells": cells, "sort": sort or {}, "tone": tone, "tags": list(tags),
            "actions": list(actions), "values": values or {}, "warn": warn}


def column(key, title, width=0, **extra):
    """A table column. Width 0 takes the space that is left."""
    return {"key": key, "title": title, "width": width, **extra}


def action(label, confirm="", danger=False, form=None):
    return {"label": label, "confirm": confirm, "danger": danger, "form": form or []}


def field(id, label, placeholder="", options=None, value=""):
    return {"id": id, "label": label, "placeholder": placeholder,
            "options": options or [], "value": value}


def pick(rows, id):
    for item in rows:
        if item["id"] == id:
            return item
    raise ToolError("That item is gone. Refresh and try again.")


def udev():
    """Every device udev knows, from its database: this never wakes hardware."""
    devices = []
    for block in run("udevadm", "info", "--export-db").split("\n\n"):
        values = {}
        for line in block.splitlines():
            if line.startswith("E: ") and "=" in line:
                key, value = line[3:].split("=", 1)
                values[key] = value
        if values:
            devices.append(values)
    return devices


@functools.lru_cache(maxsize=1)
def dmi():
    base = Path("/sys/class/dmi/id")
    return {name: read(base / name) for name in
            ("sys_vendor", "product_name", "board_name", "bios_version", "bios_date")}


def place(text, kind="any"):
    """The real path of something typed in, checked to exist."""
    if not (text or "").strip():
        raise ToolError("Choose a folder first")
    path = Path(os.path.realpath(os.path.expanduser(text.strip())))
    if not path.exists():
        raise ToolError(f"{path} does not exist")
    if kind == "folder" and not path.is_dir():
        raise ToolError(f"{path} is not a folder")
    return path


def short(path):
    path = str(path)
    return "~" + path[len(str(HOME)):] if path == str(HOME) or path.startswith(f"{HOME}/") else path


# Losing one of these whole would break the desktop or lose everything at once.
KEEP = {HOME / name for name in (
    "", ".config", ".local", ".local/share", ".local/state", ".local/bin", ".ssh", ".gnupg", ".cache",
    "cachyos-dotfiles", "Documents", "Downloads", "Pictures", "Videos", "Music", "Desktop", "projects")}


def changeable(text):
    """A path that may be removed or rewritten: yours, and not a whole main folder.
    A link stays a link here, so only the link itself is affected."""
    raw = Path(os.path.abspath(os.path.expanduser(text)))
    path = Path(os.path.realpath(raw.parent)) / raw.name
    if not os.path.lexists(path):
        raise ToolError(f"{short(path)} is gone. Refresh and try again.")
    roots = (HOME, Path("/run/media") / USER, Path("/mnt"), Path("/tmp"))
    if path in KEEP or not any(base in path.parents for base in roots) or os.path.ismount(path):
        raise ToolError(f"{short(path)} is protected here")
    return path


def trash(path):
    run("gio", "trash", "--", str(path), timeout=300)


def show(path):
    """Show something in the file manager."""
    attempt("busctl", "--user", "call", "org.freedesktop.FileManager1", "/org/freedesktop/FileManager1",
            "org.freedesktop.FileManager1", "ShowItems", "ass", "1", Path(path).as_uri(), "")


def filesystem(path):
    """Type, device and ID of the filesystem holding a path."""
    out = run("findmnt", "-no", "FSTYPE,SOURCE,UUID", "-T", str(path)).split()
    return (out + ["", "", ""])[:3]


def typed(form, name):
    """Checks the name typed to confirm something that can't be undone."""
    if (form.get("typed") or "").strip() != name:
        raise ToolError(f"Type {name} exactly to confirm")


def must_type(name="{name}"):
    return {**field("typed", f"Type {name} to confirm"), "must": name}
