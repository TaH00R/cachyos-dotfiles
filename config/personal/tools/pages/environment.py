"""Environment variables for your session.

Changes go to one file that uwsm loads at sign-in, and git ignores it because
values can be private. Variables set anywhere else can be overridden, not edited.
"""

import json
import os
import re
import shlex
from pathlib import Path

from common import HOME, ToolError, action, attempt, column, edit, field, read, row, run

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
MINE = CONFIG / "uwsm/env.d/95-tools.sh"
HEADER = "# Written by the system tools window. Loaded by uwsm at sign-in.\n"
SECRET = re.compile(r"TOKEN|SECRET|PASS(WORD|WD|PHRASE)|API_?KEY|PRIVATE|CREDENTIAL|_KEY$|_PAT$", re.I)
# Set fresh for each session: a fixed value would break the next sign-in.
SESSION = re.compile(r"^(WAYLAND_DISPLAY|DISPLAY|HOME|USER|LOGNAME|SHELL|PWD|OLDPWD|SHLVL|_|"
                     r"DBUS_SESSION_BUS_ADDRESS|HYPRLAND_\w+|HL_\w+|MANAGERPID\w*|UWSM_\w+|XAUTHORITY|"
                     r"XDG_(RUNTIME_DIR|SEAT\w*|SESSION_\w+|VTNR|CURRENT_DESKTOP|BACKEND))$")


def saved():
    values = {}
    for line in read(MINE).splitlines():
        if line.startswith("export "):
            try:
                name, value = shlex.split(line[7:])[0].split("=", 1)
            except (ValueError, IndexError):
                continue
            values[name] = value
    return values


def write(values):
    MINE.parent.mkdir(parents=True, exist_ok=True)
    text = HEADER + "".join(f"export {k}={shlex.quote(v)}\n" for k, v in sorted(values.items()))
    temporary = MINE.with_name(".95-tools.tmp")
    temporary.unlink(missing_ok=True)
    with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        file.write(text)
    temporary.replace(MINE)


def current():
    out = run("busctl", "--user", "get-property", "org.freedesktop.systemd1",
              "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager",
              "Environment", "--json=short")
    return dict(item.split("=", 1) for item in json.loads(out)["data"])


def sources():
    """Variable -> the last file that sets it."""
    files = [Path("/etc/environment"), *sorted(CONFIG.glob("environment.d/*.conf")),
             CONFIG / "uwsm/env", *sorted(CONFIG.glob("uwsm/env.d/*")),
             CONFIG / "uwsm/env-hyprland", *sorted(CONFIG.glob("uwsm/env-hyprland.d/*"))]
    found = {}
    for path in files:
        if path.is_file():
            for name in re.findall(r"^\s*(?:export\s+)?([A-Za-z_]\w*)=", read(path), re.M):
                found[name] = path
    return found


def load(options):
    now, mine, where = current(), saved(), sources()
    rows = []
    for name in sorted({*now, *mine}):
        value = mine.get(name, now.get(name, ""))
        own, secret = name in mine, bool(SECRET.search(name))
        fixed = bool(SESSION.match(name)) or name == "PATH"
        pending = own and now.get(name) != value
        path = where.get(name)
        rows.append(row(
            name,
            {"name": name, "value": "••••••••" if secret else value,
             "source": "You" if own else str(path).replace(str(HOME), "~") if path else "Session",
             "state": "Next sign-in" if pending else "Active"},
            None, "warn" if pending else "", (["mine"] if own else []) + (["files"] if path else []),
            ([] if fixed else ["edit"]) + (["remove"] if own else []) + ["copy"]
            + (["open"] if path and not own else []),
            {"name": name, "value": "" if secret else value}))
    return {
        "columns": [column("name", "Name", 240), column("value", "Value"),
                    column("source", "Set by", 210), column("state", "State", 95)],
        "rows": rows, "toolbar": ["add"],
        "actions": {
            "add": action("Add variable", form=[field("name", "Name", "EDITOR"),
                                                field("value", "Value", "nvim")]),
            "edit": action("Change", form=[field("value", "Value")]),
            "remove": action("Remove", "Remove your value for {name}? If something else sets it, "
                             "that value comes back at the next sign-in.", True),
            "copy": action("Copy value"), "open": action("Open file")},
        "filters": [["", "All"], ["mine", "Yours"], ["files", "From files"]],
        "summary": "Changes apply at your next sign-in",
    }


def value_of(name):
    mine, now = saved(), current()
    if name not in mine and name not in now:
        raise ToolError("That variable is gone")
    return mine.get(name, now.get(name, ""))


def detail(id):
    secret = SECRET.search(id)
    path = sources().get(id)
    return {"lines": [["Set by", str(path) if path else "The session"]]
            + ([["Hidden", "This looks private. Use Copy value."]] if secret else []),
            "text": "" if secret else value_of(id).replace(":", "\n") if "PATH" in id or "DIRS" in id
            else value_of(id)}


def act(name, id, form):
    mine = saved()
    if name in ("add", "edit"):
        key = (form.get("name") or "").strip() if name == "add" else id
        value = form.get("value") or ""
        if not re.fullmatch(r"[A-Za-z_]\w*", key, re.A):
            raise ToolError("Names use letters, digits and _, and don't start with a digit")
        if SESSION.match(key):
            raise ToolError(f"{key} is set fresh for every session and can't be fixed here")
        if key == "PATH":
            raise ToolError("Change PATH in ~/.config/uwsm/env.d/90-personal.sh, where it can be extended")
        if "\n" in value or "\0" in value:
            raise ToolError("The value must be a single line")
        write({**mine, key: value})
        return f"{key} is saved and applies at your next sign-in"
    if name == "remove":
        if mine.pop(id, None) is None:
            raise ToolError("That variable isn't one of yours")
        write(mine)
        return f"Removed {id}"
    if name == "copy":
        import subprocess
        # Marked private so clipboard history can skip it.
        flags = ["--sensitive"] if SECRET.search(id) else []
        subprocess.run(["wl-copy", *flags], input=value_of(id), text=True, check=True, timeout=5,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "Copied"
    if name == "open" and id in sources():
        edit(sources()[id])
        return "Opened"
    raise ToolError("Unknown action")
