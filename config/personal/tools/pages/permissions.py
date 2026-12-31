"""File permissions, in words instead of numbers."""

import grp
import os
import pwd
import stat
from pathlib import Path

from common import (HOME, KEEP, USER, ToolError, action, changeable, checkpoint, column, field, options, place, root,
                    row, short)

LEVELS = ["Nothing", "Read", "Read and write", "Read and run", "Read, write and run"]
BITS = dict(zip(LEVELS, (0, 4, 6, 5, 7)))
WORDS = {**{v: k for k, v in BITS.items()}, 1: "Run", 2: "Write", 3: "Write and run"}
SCOPES = ["Only this", "Everything inside too"]


def named(call, number):
    try:
        return call(number)[0]
    except KeyError:
        return str(number)


def describe(path, name):
    info = path.lstat()
    mode = stat.S_IMODE(info.st_mode)
    link, folder = stat.S_ISLNK(info.st_mode), stat.S_ISDIR(info.st_mode)
    # Others may write, without the sticky bit that protects shared folders like /tmp.
    risky = not link and bool(mode & 0o002) and not mode & 0o1000
    secret = path.parent.name in (".ssh", ".gnupg") and not name.endswith((".pub", "known_hosts", "config"))
    risky = risky or (secret and not link and bool(mode & 0o077))
    owner, group = named(pwd.getpwuid, info.st_uid), named(grp.getgrgid, info.st_gid)
    levels = [WORDS[mode >> shift & 7] for shift in (6, 3, 0)]
    values = dict(zip(("owner", "group", "others"), levels))
    return row(
        str(path), {"name": name + ("/" if folder else ""), "owner": f"{owner}:{group}", "you": levels[0],
                    "group": levels[1], "others": levels[2], "mode": f"{mode:o}"},
        None, "warn" if risky else "muted" if link else "", ["risky"] if risky else [],
        [] if link else (["into"] if folder else []) + ["change"]
        + ([] if folder else ["norun" if mode & 0o111 else "run"]) + ["give"],
        {**values, "user": owner, "team": group, "scope": SCOPES[0]})


def load(opts):
    path = place(opts.get("path") or "~")
    rows = [describe(path, ".")] if path.is_dir() else [describe(path, path.name)]
    if path.is_dir():
        for item in sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            try:
                rows.append(describe(item, item.name))
            except OSError:
                continue
    levels = [field("owner", "Owner may", options=LEVELS), field("group", "Group may", options=LEVELS),
              field("others", "Everyone else may", options=LEVELS), field("scope", "Apply to", options=SCOPES)]
    return {
        "inputs": [{"id": "path", "label": "File or folder", "value": short(path), "browse": True}],
        "columns": [column("name", "Name"), column("owner", "Owner", 130), column("you", "Owner may", 150),
                    column("group", "Group may", 150), column("others", "Others may", 150),
                    column("mode", "Code", 50)],
        "rows": rows, "toolbar": ["up"], "activate": ["into", "change"],
        "actions": {
            "into": action("Open"), "up": action("Up"), "change": action("Change", form=levels),
            "run": action("Allow running"), "norun": action("Stop running"),
            "give": action("Change owner", form=[field("user", "User"), field("team", "Group"),
                                                 field("scope", "Apply to", options=SCOPES)])},
        "filters": [["", "All"], ["risky", "Risky"]],
        "summary": f"{sum('risky' in r['tags'] for r in rows)} open to more people than they should be",
        "empty": "Nothing risky here",
    }


def detail(id):
    path = Path(id)
    info = path.lstat()
    return {"lines": [["Path", id], ["Permissions", stat.filemode(info.st_mode)],
                      ["Owner", named(pwd.getpwuid, info.st_uid)], ["Group", named(grp.getgrgid, info.st_gid)]]
            + ([["Links to", os.readlink(path)]] if path.is_symlink() else [])}


def inside(path):
    yield path
    if path.is_dir():
        for folder, folders, files in os.walk(path):
            folders[:] = [f for f in folders if not os.path.ismount(os.path.join(folder, f))]
            for name in folders + files:
                checkpoint("Changing permissions")
                item = Path(folder, name)
                if not item.is_symlink():
                    yield item


def allowed(id, everything):
    """Main folders may be changed themselves, but not with everything inside."""
    path = Path(id)
    if not everything and path in KEEP and path != HOME:
        return path
    return changeable(id)


def act(name, id, form):
    if name == "up":
        return {"open": {"page": "permissions", "options": {
            "path": str(place(options().get("path") or "~").parent)}}}
    if name == "into":
        return {"open": {"page": "permissions", "options": {"path": id}}}
    everything = form.get("scope") == SCOPES[1]
    path = allowed(id, everything)
    if path.is_symlink():
        raise ToolError("A link has no permissions of its own")
    if name == "give":
        user, team = (form.get("user") or "").strip(), (form.get("team") or "").strip()
        try:
            pwd.getpwnam(user), grp.getgrnam(team)
        except KeyError:
            raise ToolError("There is no such user or group") from None
        root("chown", "-h", *(["-R", "-P"] if everything else []), f"{user}:{team}", "--", str(path))
        return f"{path.name} belongs to {user}"
    mode = stat.S_IMODE(path.stat().st_mode)
    if name in ("run", "norun"):
        # Those who may read it may run it.
        mode = mode | (mode & 0o444) >> 2 if name == "run" else mode & ~0o111
        steps = [(path, mode)]
    elif name == "change":
        try:
            wanted = [BITS[form.get(k)] for k in ("owner", "group", "others")]
        except KeyError:
            raise ToolError("Choose what everyone may do") from None
        base = wanted[0] << 6 | wanted[1] << 3 | wanted[2]

        def fit(item):
            info = item.stat()
            if item == path:
                return base | info.st_mode & 0o7000
            # Folders need "run" to be opened; files inside keep whether they can run.
            read_ = (base & 0o444) >> 2
            runs = read_ if item.is_dir() or info.st_mode & 0o100 else 0
            return base & ~0o111 | runs | info.st_mode & 0o7000

        if path.is_dir() and wanted[0] & 5 != 5:
            raise ToolError("You need to read and run a folder, or you can't open it any more")
        steps = [(item, fit(item)) for item in (inside(path) if everything else [path])]
    else:
        raise ToolError("Unknown action")
    try:
        for item, new in reversed(steps):
            os.chmod(item, new, follow_symlinks=True)
    except PermissionError:
        raise ToolError(f"{item.name} is not yours. Change its owner first.") from None
    return f"Changed {len(steps)} item" + ("s" if len(steps) > 1 else "")
