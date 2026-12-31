"""Users and groups."""

import grp
import os
import pwd
import re

from common import ToolError, action, attempt, column, field, root, row, terminal

NAME = re.compile(r"[a-z_][a-z0-9_-]{0,30}")
ME = pwd.getpwuid(os.getuid()).pw_name


def person(user):
    return user.pw_uid == 0 or 1000 <= user.pw_uid < 60000


def shells():
    found = set(open("/etc/shells").read().split())
    return [path for path in ("/usr/bin/bash", "/usr/bin/zsh", "/usr/bin/fish") if path in found]


def groups_of(user):
    return sorted({g.gr_name for g in grp.getgrall() if user.pw_name in g.gr_mem or g.gr_gid == user.pw_gid})


def load(options):
    online = {line.split()[2] for line in attempt("loginctl", "list-sessions", "--no-legend").splitlines()
              if len(line.split()) > 2}
    rows = []
    for user in pwd.getpwall():
        real = person(user)
        actions = ["password", "join", "leave"] if real else []
        if real and user.pw_uid and user.pw_name != ME:
            actions += ["lock", "unlock", "delete"]
        rows.append(row(
            "user:" + user.pw_name,
            {"name": user.pw_name, "number": str(user.pw_uid),
             "about": user.pw_gecos.split(",")[0], "members": ", ".join(groups_of(user)),
             "kind": "You" if user.pw_name == ME else "Signed in" if user.pw_name in online
             else "User" if real else "System"},
            {"number": user.pw_uid}, "ok" if user.pw_name in online else "" if real else "muted",
            ["people" if real else "service"], actions))
    for group in grp.getgrall():
        own = 1000 <= group.gr_gid < 60000
        rows.append(row(
            "group:" + group.gr_name,
            {"name": group.gr_name, "number": str(group.gr_gid), "about": "",
             "members": ", ".join(group.gr_mem), "kind": "Group"},
            {"number": group.gr_gid}, "" if own or group.gr_mem else "muted", ["group"],
            ["delete-group"] if own else []))
    names = sorted(g.gr_name for g in grp.getgrall())
    return {
        "columns": [column("name", "Name", 170), column("number", "ID", 70, right=True),
                    column("about", "Full name", 180), column("members", "Groups / members"),
                    column("kind", "Type", 90)],
        "rows": rows, "order": ["number", False], "toolbar": ["add", "add-group"],
        "filters": [["people", "People"], ["group", "Groups"], ["service", "System accounts"]],
        "actions": {
            "add": action("Add user", form=[
                field("name", "User name", "sam"), field("full", "Full name", "Sam Doe"),
                field("shell", "Shell", options=shells(), value=shells()[0] if shells() else ""),
                field("admin", "Administrator", options=["No", "Yes"], value="No")]),
            "add-group": action("Add group", form=[field("name", "Group name", "family")]),
            "password": action("Change password"),
            "join": action("Add to group", form=[field("group", "Group", options=names)]),
            "leave": action("Remove from group", form=[field("group", "Group", options=names)]),
            "lock": action("Lock password", "Stop {name} from signing in with a password?", True),
            "unlock": action("Unlock password"),
            "delete": action("Delete user", "Delete the account {name}? The files in their home folder "
                             "are kept.", True),
            "delete-group": action("Delete group", "Delete the group {name}?", True)},
        "summary": f"Signed in as {ME}",
    }


def detail(id):
    kind, name = id.split(":", 1)
    try:
        if kind == "group":
            group = grp.getgrnam(name)
            main = [u.pw_name for u in pwd.getpwall() if u.pw_gid == group.gr_gid]
            return {"lines": [["Group ID", str(group.gr_gid)], ["Members", ", ".join(group.gr_mem) or "None"],
                              ["Main group of", ", ".join(main) or "Nobody"]]}
        user = pwd.getpwnam(name)
    except KeyError:
        raise ToolError("That account is gone") from None
    return {"lines": [["User ID", str(user.pw_uid)], ["Full name", user.pw_gecos.split(",")[0] or "None"],
                      ["Home", user.pw_dir], ["Shell", user.pw_shell],
                      ["Administrator", "Yes" if user.pw_uid == 0 or "wheel" in groups_of(user) else "No"],
                      ["Groups", ", ".join(groups_of(user))]]}


def act(name, id, form):
    if name in ("add", "add-group"):
        title = (form.get("name") or "").strip()
        if not NAME.fullmatch(title):
            raise ToolError("Use lowercase letters, digits, - and _, starting with a letter")
        if name == "add-group":
            root("groupadd", "--", title)
            return f"Added the group {title}"
        full, shell = (form.get("full") or "").strip(), form.get("shell")
        if re.search(r"[:,\x00-\x1f]", full):
            raise ToolError("The full name can't contain : or ,")
        if shell not in shells():
            raise ToolError("Choose a shell from the list")
        extra = ["-G", "wheel"] if form.get("admin") == "Yes" else []
        root("useradd", "-m", "-c", full, "-s", shell, *extra, "--", title)
        return f"Added {title}. Set a password so they can sign in."

    kind, target = id.split(":", 1)
    if kind == "group" and name == "delete-group":
        try:
            if not 1000 <= grp.getgrnam(target).gr_gid < 60000:
                raise ToolError("System groups can't be deleted here")
        except KeyError:
            raise ToolError("That group is gone") from None
        root("groupdel", "--", target)
        return f"Deleted the group {target}"

    try:
        user = pwd.getpwnam(target)
    except KeyError:
        raise ToolError("That account is gone") from None
    if kind != "user" or not person(user):
        raise ToolError("System accounts can't be changed here")
    if name == "password":
        # passwd asks in a terminal, so the password never passes through this window.
        terminal(f"Password for {target}", *(["passwd"] if target == ME else ["sudo", "passwd", target]))
        return "Continue in the terminal"
    if name in ("join", "leave"):
        group = form.get("group")
        if group not in {g.gr_name for g in grp.getgrall()}:
            raise ToolError("Choose a group from the list")
        if name == "leave" and group == "wheel" and target == ME:
            raise ToolError("That would remove your own administrator rights")
        root("gpasswd", "-a" if name == "join" else "-d", target, group)
        return (f"Added {target} to {group}" if name == "join" else f"Removed {target} from {group}") \
            + ". It applies at their next sign-in."
    if target == ME or user.pw_uid == 0:
        raise ToolError("That can't be done to this account")
    if name in ("lock", "unlock"):
        root("usermod", "-L" if name == "lock" else "-U", "--", target)
        return f"{'Locked' if name == 'lock' else 'Unlocked'} {target}"
    if name == "delete":
        root("userdel", "--", target)
        return f"Deleted {target}. Their files are still in {user.pw_dir}."
    raise ToolError("Unknown action")
