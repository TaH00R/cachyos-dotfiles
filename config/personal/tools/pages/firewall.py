"""Firewall rules (ufw), and what it blocked lately."""

import ipaddress
import json
import re
from collections import Counter

from common import ToolError, action, attempt, column, field, one_line, read, root, row
from pages.ports import service

FILES = ("/etc/ufw/user.rules", "/etc/ufw/user6.rules")
WORDS = {"allow": "Allow", "deny": "Block", "reject": "Refuse", "limit": "Allow, slow down repeats"}
VERBS = {v: k for k, v in WORDS.items()}
ANY = {"0.0.0.0/0", "::/0"}

ACTIONS = {
    "add": action("Add rule", form=[
        field("what", "What to do", options=list(WORDS.values()), value="Allow"),
        field("way", "Direction", options=["Incoming", "Outgoing"], value="Incoming"),
        field("port", "Port", "8080, or 6000:6010 for a range"),
        field("protocol", "Kind", options=["Both", "TCP", "UDP"], value="Both"),
        field("from", "Only for this address", "192.168.1.0/24, or empty for everyone"),
        field("note", "Note", "Web server")]),
    "on": action("Turn on", "Turn the firewall on?"),
    "off": action("Turn off", "Turn the firewall off? Everything on your network can then reach your open ports.", True),
    "delete": action("Delete", "Delete the rule {name}?", True),
    "allow": action("Allow this", "Let {name} in from now on, from any address?"),
}


def rules():
    """Each rule as ufw stores it, IPv4 and IPv6 twins joined."""
    found = {}
    for path in FILES:
        for line in read(path).splitlines():
            if not line.startswith("### tuple ### "):
                continue
            parts, note = line[14:].split(), ""
            if parts[-1].startswith("comment="):
                try:
                    note = bytes.fromhex(parts.pop()[8:]).decode(errors="replace")
                except ValueError:
                    pass
            forward = parts[0].startswith("route:")
            if len(parts) < 7:
                continue
            what, protocol, port, target, from_port, source = parts[:6]
            # Rules made from an app profile name the app too.
            app, from_app = (p.replace("%20", " ") for p in parts[6:8]) if len(parts) == 9 else ("-", "-")
            way, _, device = parts[-1].partition("_")
            what, _, log = what.removeprefix("route:").partition("_")
            rule = {"what": what, "log": log, "protocol": protocol, "port": port, "from_port": from_port,
                    "to": "any" if target in ANY else target, "from": "any" if source in ANY else source,
                    "way": way, "device": device, "app": "" if app == "-" else app,
                    # Rules this page can show but not rebuild as a command.
                    "fixed": forward or from_app != "-" or "!" in device}
            found[json.dumps(rule, sort_keys=True)] = note
    return found


def arguments(rule):
    """The rule as ufw's command line takes it."""
    args = [rule["what"], rule["way"]] + (["on", rule["device"]] if rule["device"] else []) \
        + ([rule["log"]] if rule["log"] else [])
    args += ["from", rule["from"]] + (["port", rule["from_port"]] if rule["from_port"] != "any" else [])
    args += ["to", rule["to"]]
    if rule["app"]:
        return args + ["app", rule["app"]]
    args += ["port", rule["port"]] if rule["port"] != "any" else []
    return args + (["proto", rule["protocol"]] if rule["protocol"] != "any" else [])


def blocked():
    """(source, port, kind) -> how often, from the kernel's log."""
    count = Counter()
    out = attempt("journalctl", "-k", "-q", "--no-pager", "-n", "2000", "-g", "UFW BLOCK", "-o", "cat", ok=(0, 1), timeout=20)
    for line in out.splitlines():
        values = dict(re.findall(r"\b(IN|SRC|DST|PROTO|DPT)=(\S+)", line))
        if values.get("IN") and values.get("SRC"):
            try:
                source = str(ipaddress.ip_address(values["SRC"]))
            except ValueError:
                continue
            count[source, values.get("DPT", ""), values.get("PROTO", "").lower()] += 1
    return count


def nearby(source):
    """Whether an address is on your own network."""
    try:
        found = ipaddress.ip_address(source)
    except ValueError:
        return False
    return found.is_private or found.is_link_local


def policy(name):
    found = re.search(rf'^DEFAULT_{name}_POLICY="(\w+)"', read("/etc/default/ufw"), re.M)
    return {"ACCEPT": "allowed", "DROP": "blocked", "REJECT": "refused"}.get(found[1] if found else "", "unknown")


def load(opts):
    on = re.search(r"^ENABLED=yes", read("/etc/ufw/ufw.conf"), re.M) is not None
    rows = []
    for id, note in rules().items():
        rule = json.loads(id)
        kind = "TCP and UDP" if rule["protocol"] == "any" else rule["protocol"].upper()
        rows.append(row(
            "rule:" + id,
            {"name": f"Port {rule['port']}" if rule["port"] != "any" else "Every port", "kind": kind,
             "state": WORDS.get(rule["what"], rule["what"]), "about": note or rule["app"] or service(rule["port"], "tcp"),
             "way": ("Special" if rule["fixed"] else "Incoming" if rule["way"] == "in" else "Outgoing")
             + (f" on {rule['device']}" if rule["device"] else ""),
             "from": "Everyone" if rule["from"] == "any" else rule["from"]},
            None, "ok" if rule["what"] in ("allow", "limit") else "bad", ["rule"], [] if rule["fixed"] else ["delete"]))
    for (source, port, kind), times in blocked().most_common(150):
        usable = port and kind in ("tcp", "udp")
        kind = {"2": "igmp"}.get(kind, kind)
        rows.append(row(
            f"block:{source}|{port}|{kind}",
            {"name": f"Port {port}" if port else "No port", "kind": kind.upper(), "state": f"Blocked {times}×",
             "about": service(port, kind) if usable else "", "way": "Incoming", "from": source},
            {"state": times}, "muted", ["blocked"], ["allow"] if usable and nearby(source) else []))
    return {
        "columns": [column("name", "Port", 110), column("kind", "Kind", 100), column("state", "Rule", 180),
                    column("way", "Direction", 130), column("from", "From", 180), column("about", "About")],
        "rows": rows, "actions": ACTIONS, "toolbar": ["add", "off" if on else "on"],
        "filters": [["rule", "Rules"], ["blocked", "Blocked lately"]],
        "summary": f"The firewall is {'on' if on else 'OFF'}. By default: in {policy('INPUT')}, out {policy('OUTPUT')}",
        "empty": "No rules of your own" if on else "The firewall is off",
    }


def detail(id):
    kind, rest = id.split(":", 1)
    if kind == "rule" and json.loads(rest)["fixed"]:
        return {"lines": [], "text": "This rule can only be changed with the ufw command in a terminal."}
    if kind == "rule":
        return {"lines": [["As a command", "ufw " + " ".join(arguments(json.loads(rest)))]]}
    source, port, protocol = rest.split("|")
    own = nearby(source)
    return {"lines": [["From", source], ["That is", "On your own network" if own else "On the internet"], ["Port", port or "None"]],
            "text": "Usually harmless: devices announcing themselves." if own else
            "Usually a late reply to a connection that was already closed. Nothing to do."}


def change(form):
    port = (form.get("port") or "").strip()
    protocol = {"TCP": "tcp", "UDP": "udp"}.get(form.get("protocol"), "")
    ends = port.split(":")
    if not re.fullmatch(r"\d{1,5}(:\d{1,5})?", port) or not all(1 <= int(p) <= 65535 for p in ends) \
            or len(ends) == 2 and int(ends[0]) >= int(ends[1]):
        raise ToolError("Give a port from 1 to 65535, or a range such as 6000:6010")
    if len(ends) == 2 and not protocol:
        raise ToolError("Choose TCP or UDP for a range")
    if form.get("what") not in VERBS:
        raise ToolError("Choose what to do")
    source = (form.get("from") or "").strip() or "any"
    if source != "any":
        try:
            source = str(ipaddress.ip_network(source, strict=False))
        except ValueError:
            raise ToolError("Give an address such as 192.168.1.20 or 192.168.1.0/24") from None
    args = [VERBS[form["what"]], "out" if form.get("way") == "Outgoing" else "in", "from", source, "to", "any",
            "port", port, *(["proto", protocol] if protocol else [])]
    if note := (form.get("note") or "").strip():
        if "'" in note:
            raise ToolError("The note can't contain '")
        args += ["comment", one_line(note, "Note")]
    return args


def act(name, id, form):
    if name == "add":
        root("ufw", *change(form))
        return "Rule added"
    if name in ("on", "off"):
        root("ufw", *(["--force", "enable"] if name == "on" else ["disable"]))
        return "The firewall is on" if name == "on" else "The firewall is off"
    kind, rest = id.split(":", 1)
    if name == "delete" and kind == "rule" and rest in rules():
        rule = json.loads(rest)
        root("ufw", "--force", "delete", *arguments(rule))
        return "Rule deleted"
    if name == "allow" and kind == "block":
        _, port, protocol = rest.split("|")
        root("ufw", *change({"what": "Allow", "port": port, "protocol": protocol.upper()}))
        return f"Port {port} is open"
    raise ToolError("That rule is gone. Refresh and try again.")
