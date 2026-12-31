"""Kernel manager: installed kernels, others to install, the scheduler and modules."""

import ast
import platform
import re
from pathlib import Path

from common import ToolError, action, attempt, column, field, pick, read, row, run, size, terminal

PARTS = ("", "-headers", "-nvidia-open", "-nvidia", "-zfs", "-r8125")
KERNEL = re.compile(r"linux(-(?!api|firmware|tools|docs)[a-z0-9-]+)?")


def scheduler():
    return attempt("scxctl", "get", default="").strip()


def schedulers():
    found = re.search(r"\[.*\]", attempt("scxctl", "list"))
    try:
        return ast.literal_eval(found[0]) if found else []
    except (ValueError, SyntaxError):
        return []


def installed():
    """Kernel package -> the version folder it runs from."""
    return {read(p): p.parent.name for p in Path("/usr/lib/modules").glob("*/pkgbase")}


def load(options):
    rows, running, have = [], platform.release(), installed()
    versions = {}
    for block in attempt("pacman", "-Qi", *have, ok=None).split("\n\n") if have else []:
        info = {k.strip(): v.strip() for k, v in
                (line.split(" : ", 1) for line in block.splitlines() if " : " in line)}
        if "Name" in info:
            versions[info["Name"]] = info
    for name, folder in sorted(have.items()):
        now = folder == running
        info = versions.get(name, {})
        rows.append(row(
            "kernel:" + name,
            {"name": name, "version": info.get("Version", folder), "about": info.get("Description", ""),
             "state": "Running" if now else "Installed"},
            {"state": 0 if now else 1}, "ok" if now else "", ["kernel"],
            [] if now or len(have) < 2 else ["remove"]))
    seen = set(have)
    lines = attempt("pacman", "-Ss", "^linux").splitlines()
    for head, about in zip(lines[::2], lines[1::2]):
        name, version = head.split("/", 1)[1].split()[:2]
        if name in seen or not KERNEL.fullmatch(name) or name.endswith(PARTS[1:]) \
                or "kernel and modules" not in about.lower():
            continue
        seen.add(name)
        rows.append(row(
            "kernel:" + name,
            {"name": name, "version": version, "about": about.strip(), "state": "Available"},
            {"state": 2}, "muted", ["available"], ["install"]))
    for line in read("/proc/modules").splitlines():
        name, bytes_, uses, users = line.split()[:4]
        rows.append(row(
            "module:" + name,
            {"name": name, "version": size(int(bytes_)), "state": "Loaded",
             "about": "Used by " + users.strip(",").replace(",", ", ") if users != "-" else ""},
            {"state": 3}, "muted", ["module"]))
    options_ = [field("name", "Scheduler", options=["Kernel default", *schedulers()], value="Kernel default")]
    return {
        "columns": [column("name", "Name", 260), column("version", "Version / size", 150),
                    column("about", "Description"), column("state", "State", 90)],
        "rows": rows, "order": ["state", False],
        "actions": {
            "install": action("Install", "Install {name}? A terminal opens to show what it does "
                              "and ask for your password."),
            "remove": action("Remove", "Remove {name}? A terminal opens to confirm.", True),
            "scheduler": action("CPU scheduler", form=options_)},
        "toolbar": ["scheduler"] if len(options_[0]["options"]) > 1 else [],
        "filters": [["kernel", "Installed"], ["available", "Available"], ["module", "Loaded modules"]],
        "summary": f"Running {running}. Scheduler: "
                   + ("kernel default" if "no scx" in scheduler() or not scheduler() else scheduler()),
    }


def detail(id):
    kind, name = id.split(":", 1)
    if name.startswith("-"):
        raise ToolError("Unknown item")
    if kind == "module":
        return {"lines": [], "text": attempt("modinfo", "--", name, default="No information").strip()}
    text = attempt("pacman", "-Qi", name) or attempt("pacman", "-Si", name)
    lines = [[k.strip(), v.strip()] for k, v in
             (line.split(" : ", 1) for line in text.split("\n\n")[0].splitlines() if " : " in line)
             if k.strip() in ("Version", "Description", "Installed Size", "Download Size",
                              "Build Date", "Install Date", "Repository")]
    result = {"lines": lines}
    if installed().get(name) == platform.release():
        result["text"] = "Started with:\n" + read("/proc/cmdline")
    return result


def act(name, id, form):
    if name == "scheduler":
        choice, active = form.get("name"), scheduler()
        idle = "no scx" in active or not active
        if choice == "Kernel default":
            if not idle:
                run("scxctl", "stop", timeout=120)
            return "Using the kernel's own scheduler"
        if choice not in schedulers():
            raise ToolError("Choose a scheduler from the list")
        run("scxctl", "start" if idle else "switch", "--sched", choice, timeout=120)
        return f"Using {choice} until you restart"

    package = id.split(":", 1)[1]
    item = pick(load({})["rows"], id)
    if name not in item["actions"]:
        raise ToolError("That kernel can't be changed: it is running, or it is the only one")
    present = set(run("pacman", "-Qq").splitlines())
    if name == "install":
        known = set(attempt("pacman", "-Ssq", f"^{re.escape(package)}").splitlines())
        # The same companions as the running kernel, or its drivers would be missing.
        running = next((k for k, v in installed().items() if v == platform.release()), "")
        wanted = [package] + [package + part for part in PARTS[1:]
                              if running + part in present and package + part in known]
        terminal(f"Install {package}", "sudo", "pacman", "-S", "--needed", *wanted)
    else:
        terminal(f"Remove {package}", "sudo", "pacman", "-Rs",
                 *[package + part for part in PARTS if package + part in present])
    return "Continue in the terminal"
