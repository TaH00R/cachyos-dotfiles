"""Startup apps: what opens when you sign in."""

import os
import shlex
from pathlib import Path

from common import HOME, ToolError, action, column, edit, field, one_line, read, row, run, slug
from pages.services import listed

MINE = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "autostart"
SYSTEM = Path("/etc/xdg/autostart")
MARK = "X-Personal-Tools=true"

ACTIONS = {
    "enable": action("Turn on"),
    "disable": action("Turn off"),
    "remove": action("Remove", "Remove {name} from startup? The app itself stays installed.", True),
    "open": action("Open file"),
    "add": action("Add app", form=[
        field("name", "Name", "Notes"), field("command", "Command", "obsidian --minimized")]),
}


def parse(path):
    """The keys of the main section of a .desktop file."""
    values, inside = {}, False
    for line in read(path).splitlines():
        line = line.strip()
        if line.startswith("["):
            inside = line == "[Desktop Entry]"
        elif inside and "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            values.setdefault(key.strip(), value.strip())
    return values


def here(values):
    """Whether an entry is meant for this desktop."""
    desktops = set(os.environ.get("XDG_CURRENT_DESKTOP", "Hyprland").split(":"))
    only = {d for d in values.get("OnlyShowIn", "").split(";") if d}
    never = {d for d in values.get("NotShowIn", "").split(";") if d}
    return not (only and not only & desktops) and not never & desktops


def load(options):
    rows = []
    names = {p.name for base in (SYSTEM, MINE) if base.is_dir() for p in base.glob("*.desktop")}
    for name in sorted(names):
        mine, system = MINE / name, SYSTEM / name
        values = {**parse(system), **parse(mine)}
        off = values.get("Hidden", "").lower() == "true"
        fits = here(values)
        actions = ["enable" if off else "disable", "open"] if fits or off else ["open"]
        if mine.exists() and not system.exists() and not mine.is_symlink():
            actions.append("remove")
        rows.append(row(
            "app:" + name,
            {"name": values.get("Name") or name.removesuffix(".desktop"),
             "command": values.get("Exec", ""), "kind": "App",
             "state": "Off" if off else "On" if fits else "Other desktops"},
            None, "ok" if fits and not off else "muted", ["app"], actions))
    for name, unit in listed("user").items():
        if unit["boot"] != "enabled" or name.endswith("@.service"):
            continue
        rows.append(row(
            "service:" + name,
            {"name": name.removesuffix(".service"), "command": unit["about"],
             "kind": "Service", "state": "On"},
            None, "ok", ["service"], ["disable"],
            warn="It moves out of this list; turn it on again from Services."))
    return {
        "columns": [column("name", "Name", 230), column("command", "Runs"),
                    column("kind", "Type", 80), column("state", "At sign-in", 120)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["add"],
        "filters": [["", "All"], ["app", "Apps"], ["service", "Services"]],
        "summary": f"{sum(r['cells']['state'] == 'On' for r in rows)} start when you sign in",
    }


def locate(name):
    if "/" in name or not name.endswith(".desktop"):
        raise ToolError("Unknown app")
    path = MINE / name if (MINE / name).exists() else SYSTEM / name
    if not path.exists():
        raise ToolError("That entry is gone")
    return path


def detail(id):
    kind, name = id.split(":", 1)
    if kind == "service":
        from pages import services
        return services.detail("user:" + name)
    path = locate(name)
    return {"lines": [["File", str(path)]] + ([["Links to", os.path.realpath(path)]]
                                              if path.is_symlink() else []),
            "text": read(path)}


def set_hidden(path, hidden):
    """Change only the Hidden line, writing through links to the real file."""
    lines, inside, result = path.read_text().splitlines(), False, []
    for line in lines:
        if line.strip().startswith("["):
            inside = line.strip() == "[Desktop Entry]"
            result.append(line)
            if inside and hidden:
                result.append("Hidden=true")
        elif not (inside and line.split("=")[0].strip() == "Hidden"):
            result.append(line)
    path.write_text("\n".join(result) + "\n")


def act(name, id, form):
    if name == "add":
        title = one_line(form.get("name"), "Name")
        command = one_line(form.get("command"), "Command")
        try:
            shlex.split(command)
        except ValueError:
            raise ToolError("The command has a quote that is never closed") from None
        path = MINE / f"{slug(title)}.desktop"
        if path.exists() or (SYSTEM / path.name).exists():
            raise ToolError("There is already a startup app with that name")
        MINE.mkdir(parents=True, exist_ok=True)
        path.write_text("[Desktop Entry]\nType=Application\n"
                        f"Name={title}\nExec={command.replace('%', '%%')}\n")
        return f"{title} will start when you sign in"

    kind, item = id.split(":", 1)
    if kind == "service" and name == "disable":
        run("systemctl", "--user", "disable", "--", item)
        return f"{item} won't start at sign-in"
    path = locate(item)
    if name == "open":
        edit(path)
        return "Opened"
    if name == "disable":
        if path.parent == SYSTEM:
            MINE.mkdir(parents=True, exist_ok=True)
            title = parse(path).get("Name", item)
            (MINE / item).write_text("[Desktop Entry]\nType=Application\n"
                                     f"Name={title}\nHidden=true\n{MARK}\n")
        else:
            set_hidden(path, True)
        return "Turned off"
    if name == "enable":
        if path.parent == MINE and MARK in read(path):
            path.unlink()  # Only our "off" note; the system's own entry applies again.
        else:
            set_hidden(path, False)
        return "Turned on"
    if name == "remove" and path.parent == MINE and not path.is_symlink():
        path.unlink()
        return "Removed"
    raise ToolError("Unknown action")
