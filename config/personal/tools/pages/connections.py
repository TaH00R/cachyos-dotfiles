"""Wi-Fi and wired connections, through NetworkManager."""

import time

from common import ToolError, action, attempt, checkpoint, column, field, options, row, run
from netinfo import nmcli

ACTIONS = {
    "scan": action("Scan again"), "radio": action("Turn Wi-Fi on or off", "Switch Wi-Fi? If you are on it, you go offline."),
    "join": action("Connect", form=[field("password", "Password")]), "open": action("Connect"),
    "up": action("Connect"), "down": action("Disconnect", "Disconnect from {name}?"),
    "auto": action("Connect by itself"), "manual": action("Don't connect by itself"),
    "password": action("Show password"),
    "dns": action("Change DNS", form=[field("servers", "DNS servers", "1.1.1.1 9.9.9.9, or empty for automatic")]),
    "forget": action("Forget", "Forget {name} and its password?", True),
}
KINDS = {"802-11-wireless": "Wi-Fi", "802-3-ethernet": "Wired", "gsm": "Mobile", "bluetooth": "Bluetooth"}


def saved():
    """UUID -> (name, kind, device, connects by itself)."""
    return {uuid: (name, KINDS[kind], device, auto == "yes") for name, uuid, kind, device, auto in
            nmcli("NAME,UUID,TYPE,DEVICE,AUTOCONNECT", "connection", "show") if kind in KINDS}


def nearby(rescan="no"):
    """Name -> strongest access point."""
    found = {}
    for used, bssid, name, channel, rate, signal, security in nmcli(
            "IN-USE,BSSID,SSID,FREQ,RATE,SIGNAL,SECURITY", "device", "wifi", "list", "--rescan", rescan, timeout=30):
        here = used == "*"
        if name and (name not in found or here or not found[name][0] and int(signal) > found[name][3]):
            found[name] = here, bssid, channel, int(signal), security.replace("--", ""), rate
    return found


def load(opts):
    rows, known, seen = [], saved(), set()
    on = attempt("nmcli", "radio", "wifi").strip() == "enabled"
    ssids = {}
    for uuid, (name, kind, *_) in known.items():
        if kind == "Wi-Fi":
            ssids[attempt("nmcli", "-g", "802-11-wireless.ssid", "connection", "show", uuid).strip() or name] = uuid
    if on:
        for name, (here, _, channel, signal, security, _) in nearby().items():
            uuid = ssids.get(name)
            seen.add(uuid)
            weak = "WEP" in security or not security
            mine = [] if not uuid else ["manual" if known[uuid][3] else "auto", "dns", "password", "forget"]
            enterprise = "802.1X" in security
            rows.append(row(
                f"saved:{uuid}" if uuid else "wifi:" + name,
                {"name": name, "kind": "Wi-Fi " + ("5 GHz" if channel >= "5" else "2.4 GHz"), "bar": "",
                 "security": security or "None", "state": "Connected" if here else "Saved" if uuid else ""},
                {"bar": signal, "state": 0 if here else 1 if uuid else 2}, "ok" if here else "warn" if weak else "",
                ["near"] + (["saved"] if uuid else []),
                (["down"] if here else ["up"] if uuid else [] if enterprise else ["open"] if not security else ["join"]) + mine,
                warn="Anyone nearby can read what you send on it unencrypted." if weak else ""))
    for uuid, (name, kind, device, auto) in known.items():
        if uuid in seen:
            continue
        rows.append(row(
            "saved:" + uuid, {"name": name, "kind": kind, "bar": "", "security": "",
                              "state": "Connected" if device else "Saved"},
            {"bar": -1, "state": 0 if device else 3}, "ok" if device else "muted", ["saved"],
            ["down" if device else "up", "manual" if auto else "auto", "dns"]
            + (["password"] if kind == "Wi-Fi" else []) + ["forget"]))
    return {
        "columns": [column("name", "Network"), column("kind", "Type", 110), column("bar", "Signal", 120, bar=True),
                    column("security", "Security", 130), column("state", "State", 100)],
        "rows": rows, "actions": ACTIONS, "toolbar": ["scan", "radio"], "order": ["state", False],
        "filters": [["", "All"], ["near", "In range"], ["saved", "Saved"]],
        "summary": "" if on else "Wi-Fi is off", "empty": "No networks found",
    }


def detail(id):
    kind, rest = id.split(":", 1)
    if kind == "wifi":
        _, bssid, channel, signal, security, rate = nearby().get(rest) or (0, "", "", 0, "", "")
        return {"lines": [["Signal", f"{signal}%"], ["Frequency", channel], ["Top speed", rate],
                          ["Security", security or "None"], ["Access point", bssid]],
                "text": "Networks with a company or university sign-in are set up with nm-connection-editor."
                if "802.1X" in security else ""}
    found = {}
    for line in run("nmcli", "-t", "connection", "show", rest).splitlines():
        key, _, value = line.partition(":")
        found[key] = value.replace("\\:", ":")
    wanted = (("Address", "IP4.ADDRESS[1]"), ("Router", "IP4.GATEWAY"), ("DNS", "IP4.DNS[1]"), ("DNS", "IP4.DNS[2]"),
              ("IPv6", "IP6.ADDRESS[1]"), ("DNS set by you", "ipv4.dns"), ("Connects by itself", "connection.autoconnect"))
    return {"lines": [[label, found[key]] for label, key in wanted if found.get(key)]}


def join(name, password):
    """Through the message bus, so the password never shows in the list of processes."""
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib

    here = nearby().get(name)
    if not here:
        raise ToolError("That network is out of range now")
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    nm, base = "org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager"

    def call(path, interface, method, args=None):
        return bus.call_sync(nm, path, interface, method, args, None, Gio.DBusCallFlags.NONE, 30000, None).unpack()

    def prop(path, interface, key):
        return call(path, "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", (interface, key)))[0]

    settings = {
        "connection": {"id": GLib.Variant("s", name), "type": GLib.Variant("s", "802-11-wireless")},
        "802-11-wireless": {"ssid": GLib.Variant("ay", name.encode())}}
    security = here[4]
    if security:
        if "WPA" not in security:
            raise ToolError("This network uses WEP, which is not safe. It is not supported here.")
        if len(password) < 8:
            raise ToolError("Wi-Fi passwords have at least 8 characters")
        only3 = "WPA3" in security and "WPA2" not in security and "WPA1" not in security
        settings["802-11-wireless-security"] = {
            "key-mgmt": GLib.Variant("s", "sae" if only3 else "wpa-psk"), "psk": GLib.Variant("s", password)}
    try:
        device = next(d for d in call(base, nm, "GetDevices")[0] if prop(d, nm + ".Device", "DeviceType") == 2)
        profile, active = call(base, nm, "AddAndActivateConnection",
                               GLib.Variant("(a{sa{sv}}oo)", (settings, device, "/")))
        for _ in range(90):
            time.sleep(0.5)
            try:
                state = prop(active, nm + ".Connection.Active", "State")
            except GLib.Error:
                state = 4  # It is removed once it has failed.
            if state == 2:
                return f"Connected to {name}"
            if state == 4:
                break
        call(profile, nm + ".Settings.Connection", "Delete")
        raise ToolError(f"Could not connect to {name}. Check the password.")
    except GLib.Error as error:
        raise ToolError(error.message.split(": ", 1)[-1]) from None
    except StopIteration:
        raise ToolError("No Wi-Fi adapter found") from None


def act(name, id, form):
    if name == "scan":
        checkpoint("Scanning")
        return f"{len(nearby('yes'))} networks in range"
    if name == "radio":
        on = run("nmcli", "radio", "wifi").strip() == "enabled"
        run("nmcli", "radio", "wifi", "off" if on else "on")
        return "Wi-Fi is off" if on else "Wi-Fi is on"
    kind, rest = id.split(":", 1)
    if kind == "wifi" and name in ("join", "open"):
        return join(rest, form.get("password") or "")
    if kind != "saved" or rest not in saved():
        raise ToolError("That connection is gone")
    if name in ("up", "down"):
        run("nmcli", "--wait", "45", "connection", name, "uuid", rest, timeout=60)
        return "Connected" if name == "up" else "Disconnected"
    if name in ("auto", "manual"):
        run("nmcli", "connection", "modify", "uuid", rest, "connection.autoconnect", "yes" if name == "auto" else "no")
        return "Saved"
    if name == "password":
        text = run("nmcli", "-s", "-g", "802-11-wireless-security.psk", "connection", "show", rest, timeout=120).strip()
        return {"message": "This is the password" if text else "It has no password", "title": saved()[rest][0], "output": text}
    if name == "dns":
        from netinfo import address
        servers = [address(s, "Each server") for s in (form.get("servers") or "").replace(",", " ").split()]
        for family, version in (("ipv4", ":"), ("ipv6", ".")):
            own = [s for s in servers if (":" in s) == (family == "ipv6")]
            run("nmcli", "connection", "modify", "uuid", rest, f"{family}.dns", " ".join(own),
                f"{family}.ignore-auto-dns", "yes" if servers else "no")
        return "Saved. It applies the next time you connect."
    if name == "forget":
        run("nmcli", "connection", "delete", "uuid", rest)
        return "Forgotten"
    raise ToolError("Unknown action")
