"""The hosts file: fixed addresses for names, asked before DNS."""

import ipaddress
import re
import socket
from pathlib import Path

from common import STATE, ToolError, action, attempt, column, edit, field, root, row, when
from netinfo import address, host_name

FILE, OLD = Path("/etc/hosts"), STATE / "hosts.previous"
shown = {"text": None}


def fields():
    return [field("address", "Address", "127.0.0.1"), field("names", "Names", "myapp.test api.myapp.test"),
            field("note", "Note", "Local development")]


ACTIONS = {
    "add": action("Add entry", form=fields()), "change": action("Change", form=fields()),
    "off": action("Turn off"), "on": action("Turn on"),
    "delete": action("Delete", "Delete the entry for {name}?", True),
    "undo": action("Undo last change", "Put back the hosts file as it was before the last change made here?"),
    "open": action("View file"),
}


def parse(line):
    """(address, names, note, is on), or None for a line that is not an entry."""
    body = line.strip()
    on = not body.startswith("#")
    body, _, note = body.lstrip("# \t").partition("#")
    parts = body.split()
    if len(parts) < 2:
        return None
    try:
        ipaddress.ip_address(parts[0].split("%")[0])
    except ValueError:
        return None
    if not all(re.fullmatch(r"[A-Za-z0-9_.-]+", name) for name in parts[1:]):
        return None
    return parts[0], parts[1:], note.strip(), on


def built(form):
    names = [host_name(name) for name in (form.get("names") or "").replace(",", " ").split()]
    if not names:
        raise ToolError("Give at least one name")
    note = " ".join((form.get("note") or "").replace("#", " ").split())
    return f"{address(form.get('address'))}\t{' '.join(names)}" + (f"  # {note}" if note else "")


def needed(entry):
    """Entries this computer relies on."""
    own = {"localhost", "ip6-localhost", "ip6-loopback", "ip6-allnodes", "ip6-allrouters", socket.gethostname()}
    return bool(own & set(entry[1])) and entry[3]


def changed(text, name, index, form):
    """The new contents of the file after one action."""
    lines = text.splitlines()
    if name == "add":
        return "\n".join([*lines, built(form)]) + "\n"
    if not 0 <= index < len(lines) or not (entry := parse(lines[index])):
        raise ToolError("That entry is gone. Refresh and try again.")
    if needed(entry):
        raise ToolError("This computer needs that entry")
    if name == "delete":
        del lines[index]
    elif name == "off":
        lines[index] = "# " + lines[index].lstrip()
    elif name == "on":
        lines[index] = lines[index].lstrip().lstrip("#").lstrip()
    elif name == "change":
        lines[index] = ("" if entry[3] else "# ") + built(form)
    else:
        raise ToolError("Unknown action")
    return "\n".join(lines) + "\n"


def load(opts):
    text = FILE.read_text()
    shown["text"] = text
    rows, taken = [], {}
    for index, line in enumerate(text.splitlines()):
        if not (entry := parse(line)):
            continue
        ip, names, note, on = entry
        fixed = needed(entry)
        family = ":" in ip
        twice = [n for n in names if on and taken.setdefault((n, family), index) != index]
        rows.append(row(
            str(index), {"name": " ".join(names), "address": ip, "about": note or ("Needed by this computer" if fixed else ""),
                         "state": "Used twice" if twice else "On" if on else "Off"},
            {}, "warn" if twice else "muted" if fixed or not on else "ok", [] if fixed else ["mine"],
            [] if fixed else ["off" if on else "on", "change", "delete"],
            {"address": ip, "names": " ".join(names), "note": note}))
    return {
        "columns": [column("name", "Name"), column("address", "Goes to", 200), column("about", "Note", 260),
                    column("state", "State", 90)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["add"] + (["undo"] if OLD.exists() else []) + ["open"],
        "filters": [["", "All"], ["mine", "Can be changed"]],
        "summary": f"Changed {when(FILE.stat().st_mtime)}. Browsers may need a restart to notice changes",
    }


def detail(id):
    entry = parse(FILE.read_text().splitlines()[int(id)])
    return {"lines": [["Line", str(int(id) + 1)], ["Address", entry[0]], *[["Name", name] for name in entry[1]]]}


def act(name, id, form):
    if name == "open":
        edit(FILE)
        return "Opened"
    text = FILE.read_text()
    if name == "undo":
        if not OLD.exists():
            raise ToolError("There is nothing to undo")
        new = OLD.read_text()
        if not any((e := parse(line)) and e[3] and "localhost" in e[1] for line in new.splitlines()):
            raise ToolError("The saved copy is damaged")
    else:
        if text != shown["text"]:
            raise ToolError("The file changed since you opened this page. Refresh and try again.")
        new = changed(text, name, int(id or -1), form)
    root("tee", str(FILE), stdin=new)
    if FILE.read_text() != new:
        raise ToolError("The file was not written completely. Look at it before restarting.")
    OLD.parent.mkdir(parents=True, exist_ok=True)
    OLD.write_text(text)
    attempt("resolvectl", "flush-caches")
    return "The last change is undone" if name == "undo" else "Saved"
