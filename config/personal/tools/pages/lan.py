"""Devices on your local network."""

import ipaddress
import json
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor

from common import STATE, ToolError, action, attempt, checkpoint, column, field, one_line, row, run, when
from netinfo import default_route, maker, nmcli, physical

LOG = STATE / "devices.json"
names = {}

ACTIONS = {
    "scan": action("Scan network", "Look for every device on this network? It sends one tiny message to each address. "
                   "Do this on your own network; a school or office may not like it."),
    "name": action("Name it", form=[field("title", "Name", "Living room TV")]),
    "ports": action("Check open ports", "Check the 100 most common ports on {name}? Only do this to devices that are yours."),
    "wake": action("Wake up"), "forget": action("Forget", "Forget {name}?"),
}


def network():
    """A stable name for the network you are on, and your own address on it."""
    device, router = default_route()
    if not device or not physical(device):
        return "", "", None
    found = json.loads(run("ip", "-j", "-4", "addr", "show", "dev", device))[0]["addr_info"]
    own = ipaddress.ip_interface(f"{found[0]['local']}/{found[0]['prefixlen']}") if found else None
    uuid = next((u for d, u in nmcli("DEVICE,UUID", "connection", "show", "--active") if d == device), device)
    return uuid, device, own


def neighbours(device):
    return {item["dst"]: item["lladdr"] for item in json.loads(run("ip", "-j", "-4", "neigh", "show", "dev", device) or "[]")
            if item.get("lladdr") and "FAILED" not in item.get("state", [])}


def announced():
    """Address -> name, from devices that announce themselves."""
    found = {}
    for line in attempt("avahi-browse", "-atrpc", timeout=6, ok=None).splitlines():
        parts = line.split(";")
        if len(parts) > 7 and parts[0] == "=" and parts[2] == "IPv4":
            found.setdefault(parts[7], parts[6].removesuffix(".local"))
    return found


def lookup(host):
    if host not in names:
        try:
            names[host] = socket.gethostbyaddr(host)[0].removesuffix(".lan").removesuffix(".local")
        except OSError:
            names[host] = ""
    return names[host]


def known():
    try:
        return json.loads(LOG.read_text())
    except (OSError, ValueError):
        return {}


def store(data):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    temporary = LOG.with_suffix(".new")
    temporary.write_text(json.dumps(data))
    temporary.replace(LOG)


def load(opts):
    id, device, own = network()
    page = {
        "columns": [column("name", "Device"), column("address", "Address", 130), column("maker", "Maker", 230),
                    column("first", "First seen", 120), column("state", "State", 100)],
        "actions": ACTIONS, "toolbar": ["scan"], "rows": [],
        "filters": [["", "All"], ["here", "Here now"], ["new", "New today"]],
        "empty": "Not connected to a local network"}
    if not own:
        return {**page, "toolbar": []}
    here, called, router = neighbours(device), announced(), default_route()[1]
    here[str(own.ip)] = open(f"/sys/class/net/{device}/address").read().strip()
    with ThreadPoolExecutor(16) as pool:
        resolved = dict(zip(here, pool.map(lookup, here)))
    data = known()
    book, now = data.setdefault(id, {}), time.time()
    for host, mac in here.items():
        item = book.setdefault(mac, {"first": now, "title": ""})
        item.update(last=now, address=host, name=called.get(host) or resolved[host] or item.get("name", ""))
    store(data)
    present = set(here.values())
    for mac, item in book.items():
        self_ = item["address"] == str(own.ip) and mac in present
        role = "This computer" if self_ else "Router" if item["address"] == router else ""
        new = now - item["first"] < 86400 and any(now - i["first"] > 86400 for i in book.values())
        page["rows"].append(row(
            mac, {"name": item["title"] or item["name"] or role or "Unknown", "address": item["address"], "maker": maker(mac),
                  "first": when(item["first"]), "state": role or ("New" if new else "Here") if mac in present
                  else when(item["last"])},
            {"address": int(ipaddress.ip_address(item["address"])), "first": item["first"],
             "state": 0 if mac in present else 1}, "ok" if mac in present else "muted",
            (["here"] if mac in present else []) + (["new"] if new else []),
            ["name"] + (["ports"] if mac in present and not self_ else ["wake"] if mac not in present else [])
            + ([] if mac in present else ["forget"]), {"title": item["title"]}))
    page.update(order=["address", False], empty="Nothing found",
                summary=f"{len(present)} here now. Devices that stay quiet show up after a scan")
    return page


def find(mac):
    item = known().get(network()[0], {}).get(mac)
    if not item:
        raise ToolError("That device is no longer in the list")
    return item


def detail(id):
    item = find(id)
    return {"lines": [["Address", item["address"]], ["Hardware address", id], ["Maker", maker(id)],
                      ["Calls itself", item["name"] or "Nothing"], ["First seen", when(item["first"])],
                      ["Last seen", when(item["last"])]]}


def sweep(own):
    """Any packet makes the kernel ask who has the address, and devices must answer that."""
    # Large networks are limited to the part around this computer.
    area = own.network if own.network.prefixlen >= 24 else ipaddress.ip_network(f"{own.ip}/24", strict=False)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        sender.setblocking(False)
        for _ in range(2):
            for index, host in enumerate(area.hosts()):
                checkpoint(f"Asking {host}")
                try:
                    sender.sendto(b"", (str(host), 9))
                except OSError:
                    pass
                if index % 16 == 0:
                    time.sleep(0.03)
            time.sleep(1.5)


def act(name, id, form):
    where, device, own = network()
    if name == "scan":
        if not own:
            raise ToolError("Not connected to a local network")
        sweep(own)
        return f"{len(neighbours(device))} devices answered"
    item = find(id)
    if name == "ports":
        host = str(ipaddress.ip_address(item["address"]))
        checkpoint(f"Checking {host}")
        out = run("nmap", "-Pn", "-n", "-F", "-T4", "--open", host, timeout=120)
        lines = [line for line in out.splitlines() if re.match(r"\d+/", line)]
        return {"message": f"{len(lines)} open ports", "title": f"Open ports on {item['title'] or item['name'] or host}",
                "output": "\n".join(lines) or "None of the 100 most common ports is open"}
    if name == "wake":
        packet = b"\xff" * 6 + bytes.fromhex(id.replace(":", "")) * 16
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sender.sendto(packet, (str(own.network.broadcast_address), 9))
        return "Sent. It works only if the device has Wake-on-LAN turned on."
    data = known()
    if name == "name":
        title = (form.get("title") or "").strip()
        data[where][id]["title"] = one_line(title, "Name")[:60] if title else ""
    elif name == "forget":
        del data[where][id]
    else:
        raise ToolError("Unknown action")
    store(data)
    return "Saved" if name == "name" else "Forgotten"
