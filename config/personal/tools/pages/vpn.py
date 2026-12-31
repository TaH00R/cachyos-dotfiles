"""VPN connections: WireGuard and OpenVPN, through NetworkManager."""

import re
import shutil
import tempfile
import urllib.request
from pathlib import Path

from common import ToolError, action, attempt, column, field, place, row, run, terminal, when
from netinfo import nmcli

ACTIONS = {
    "import": action("Add from file", form=[field("file", "File from your VPN provider", "~/Downloads/provider.conf or .ovpn")]),
    "address": action("Check public address", "Ask Cloudflare which address and country the internet sees you from?"),
    "up": action("Connect"), "down": action("Disconnect", "Disconnect {name}?"),
    "auto": action("Connect by itself"), "manual": action("Don't connect by itself"),
    "delete": action("Delete", "Delete {name}? You need the file from your provider to add it again.", True),
}


def saved():
    return {uuid: (name, kind, device, auto == "yes", int(used or 0)) for name, uuid, kind, device, auto, used in
            nmcli("NAME,UUID,TYPE,DEVICE,AUTOCONNECT,TIMESTAMP", "connection", "show") if kind in ("vpn", "wireguard")}


def load(opts):
    rows, on = [], 0
    for uuid, (name, kind, device, auto, used) in saved().items():
        on += bool(device)
        label = "WireGuard" if kind == "wireguard" else attempt(
            "nmcli", "-g", "vpn.service-type", "connection", "show", uuid).strip().rsplit(".", 1)[-1].capitalize()
        rows.append(row(
            uuid, {"name": name, "kind": label, "auto": "Yes" if auto else "No", "used": when(used) if used else "Never",
                   "state": "Connected" if device else "Off"},
            {"used": used}, "ok" if device else "", [], ["down" if device else "up", "manual" if auto else "auto", "delete"]))
    return {
        "columns": [column("name", "Name"), column("kind", "Kind", 120), column("auto", "By itself", 90),
                    column("used", "Last used", 130), column("state", "State", 110)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["import", "address"], "filters": [],
        "summary": f"{on} connected" if on else "Not connected to a VPN",
        "empty": "No VPNs yet. Add the .conf (WireGuard) or .ovpn (OpenVPN) file from your provider.",
    }


def detail(id):
    found = {}
    for line in run("nmcli", "-t", "connection", "show", id).splitlines():
        key, _, value = line.partition(":")
        found[key] = value.replace("\\:", ":")
    server = re.search(r"remote = ([^,]+)", found.get("vpn.data", ""))
    lines = [["Server", server[1]]] if server else []
    wanted = (("Address inside", "IP4.ADDRESS[1]"), ("DNS", "IP4.DNS[1]"), ("Set addresses", "ipv4.addresses"),
              ("Set DNS", "ipv4.dns"))
    lines += [[label, found[key]] for label, key in wanted if found.get(key)]
    return {"lines": lines, "text": "" if found.get("IP4.DNS[1]") or found.get("ipv4.dns") or not found.get("GENERAL.STATE") else
            "This VPN gives no DNS server, so the names you look up may still go to your own network."}


def bring_in(text):
    path = place(text)
    kind = {".conf": "wireguard", ".ovpn": "openvpn"}.get(path.suffix.lower())
    if kind == "wireguard" and "[Interface]" not in path.read_text(errors="replace"):
        kind = "openvpn"
    if not kind or path.stat().st_size > 1 << 20:
        raise ToolError("Choose the .conf or .ovpn file from your provider")
    before = set(saved())
    folder = Path(tempfile.mkdtemp())  # Only you can read it: the file holds your key.
    try:
        source = path
        if kind == "wireguard":  # The file name becomes the device name, which has strict limits.
            name = re.sub(r"[^A-Za-z0-9_-]+", "-", path.stem).strip("-")[:15] or "wg0"
            source = folder / f"{name}.conf"
            shutil.copyfile(path, source)
        run("nmcli", "connection", "import", "type", kind, "file", str(source), timeout=60)
    finally:
        shutil.rmtree(folder)
    for uuid in set(saved()) - before:
        # NetworkManager would connect right away and at every start.
        attempt("nmcli", "connection", "modify", "uuid", uuid, "connection.autoconnect", "no")
        attempt("nmcli", "connection", "down", "uuid", uuid)
    return "Added. Select it to connect."


def act(name, id, form):
    if name == "import":
        return bring_in(form.get("file"))
    if name == "address":
        request = urllib.request.Request("https://1.1.1.1/cdn-cgi/trace", headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(request, timeout=8) as answer:
                found = dict(line.split("=", 1) for line in answer.read(4096).decode().splitlines() if "=" in line)
        except OSError as error:
            raise ToolError(f"Could not ask: {error}") from None
        return f"The internet sees {found.get('ip', '?')}, in {found.get('loc', '?')}"
    if id not in saved():
        raise ToolError("That VPN is gone")
    title = saved()[id][0]
    if name == "up":
        try:
            run("nmcli", "--wait", "45", "connection", "up", "uuid", id, timeout=60)
        except ToolError as error:
            if "ecret" not in str(error) and "assword" not in str(error):
                raise
            terminal(f"Connect {title}", "nmcli", "--ask", "connection", "up", "uuid", id)
            return "It needs a password: continue in the terminal"
        return f"Connected to {title}"
    if name == "down":
        run("nmcli", "connection", "down", "uuid", id, timeout=60)
        return "Disconnected"
    if name in ("auto", "manual"):
        run("nmcli", "connection", "modify", "uuid", id, "connection.autoconnect", "yes" if name == "auto" else "no")
        return "Saved"
    if name == "delete":
        run("nmcli", "connection", "delete", "uuid", id)
        return f"Deleted {title}"
    raise ToolError("Unknown action")
