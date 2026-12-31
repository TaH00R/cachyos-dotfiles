"""Ports: what listens on this computer, who can reach it, and open connections."""

import re
import socket

import psutil

from common import ToolError, action, attempt, column, root, row, run
from netinfo import USERS, is_local, split_address
from pages import tasks

ACTIONS = {
    "end": tasks.ACTIONS["end"], "kill": tasks.ACTIONS["kill"], "lookup": action("Look up address"),
    "firewall": action("Open Firewall"), "admin": action("Name every program"),
}


def published():
    """Port -> container, for ports Docker opens itself."""
    found = {}
    for line in attempt("docker", "ps", "--format", "{{.Names}}\t{{.Ports}}", timeout=5).splitlines():
        name, _, ports = line.partition("\t")
        for first, last in re.findall(r":(\d+)(?:-(\d+))?->", ports):
            for port in range(int(first), int(last or first) + 1):
                found[str(port)] = name
    return found


def service(port, protocol):
    try:
        return socket.getservbyport(int(port), protocol)
    except (OSError, ValueError):
        return ""


def load(opts):
    rows, containers, wanted = {}, published(), opts.get("program") or ""
    for line in run("ss", "-tunapOH").splitlines():
        parts = line.split()
        protocol, state = parts[0], parts[1]
        host, port = split_address(parts[4])
        far, far_port = split_address(parts[5])
        listening = state in ("LISTEN", "UNCONN") and far_port == "*"
        user = USERS.search(line)
        name, pid = (user[1], int(user[2])) if user else ("", 0)
        docker = containers.get(port) if listening and not user else None
        name = name or (f"{docker} (Docker)" if docker else "System")
        if wanted and name != wanted or not listening and is_local(far) or state == "TIME-WAIT":
            continue
        id = f"{pid}|{protocol}|{host}|{port}|{far}|{far_port}"
        if listening:
            reach = "This computer only" if is_local(host) else "Network, by Docker" if docker \
                else "Network, if allowed"
            tone = "muted" if is_local(host) else "warn" if docker else ""
        else:
            reach, tone = f"{far}:{far_port}", ""
        started = 0
        if pid:
            try:
                started = psutil.Process(pid).create_time()
            except psutil.Error:
                continue
        rows[f"{pid}:{started}|" + id.split("|", 1)[1]] = row(
            f"{pid}:{started}|" + id.split("|", 1)[1],
            {"port": port, "protocol": protocol.upper(), "name": name, "service": service(port if listening else far_port, protocol),
             "state": "Listening" if listening else state.replace("ESTAB", "Connected").capitalize(), "reach": reach},
            {"port": int(port) if port.isdigit() else 0}, tone,
            ["listen" if listening else "open"] + (["exposed"] if listening and not is_local(host) else []),
            (["end", "kill"] if pid else []) + (["firewall"] if listening else ["lookup"]),
            warn="Your desktop depends on this: ending it can close your session." if name in tasks.VITAL else "")
    return {
        "inputs": [{"id": "program", "label": "Program", "value": wanted}],
        "columns": [column("port", "Port", 65, right=True), column("protocol", "Kind", 50), column("name", "Program", 190),
                    column("service", "Usual use", 110), column("state", "State", 100),
                    column("reach", "Reachable from")],
        "rows": list(rows.values()), "actions": ACTIONS, "toolbar": ["admin"], "order": ["port", False],
        "filters": [["", "All"], ["listen", "Listening"], ["exposed", "Open to the network"], ["open", "Connections"]],
        "summary": f"{sum('exposed' in r['tags'] for r in rows.values())} listening on the network",
        "empty": "Nothing found",
    }


def detail(id):
    process, protocol, host, port, far, far_port = id.split("|")
    lines = [["This side", f"{host}:{port}"]] + ([["Other side", f"{far}:{far_port}"]] if far_port != "*" else [])
    if process.startswith("0:"):
        return {"lines": lines, "text": "It belongs to the system. “Name every program” shows which one."}
    found = tasks.detail(process)
    return {"lines": lines + found["lines"], "text": found["text"]}


def act(name, id, form):
    if name == "admin":
        text = root("ss", "-tunlpH")
        lines = []
        for line in text.splitlines():
            parts, user = line.split(), USERS.search(line)
            lines.append(f"{parts[0]:<4} {parts[4]:<42} {user[1] if user else 'kernel'}")
        return {"message": "Looked at every program", "title": "Listening ports", "output": "\n".join(sorted(set(lines)))}
    if name == "firewall":
        return {"open": {"page": "firewall", "options": {}}}
    process, *_, far, _ = id.split("|")
    if name == "lookup":
        return {"open": {"page": "dns", "options": {"name": far}}}
    if process.startswith("0:"):
        raise ToolError("System programs can't be ended here")
    return tasks.act(name, process, form)
