"""Helpers shared by the network tools."""

import functools
import ipaddress
import json
import re
from pathlib import Path

from common import ToolError, attempt, run

USERS = re.compile(r'\("([^"]*)",pid=(\d+)')


def nmcli(fields, *args, timeout=20):
    """Rows from nmcli, with its escaped colons put back."""
    out = run("nmcli", "-t", "-f", fields, *args, timeout=timeout)
    return [[part.replace("\\:", ":").replace("\\\\", "\\") for part in re.split(r"(?<!\\):", line)]
            for line in out.splitlines()]


def physical(name):
    return Path(f"/sys/class/net/{name}/device").exists()


def default_route():
    """(device, router) of the connection in use, or empty."""
    try:
        routes = json.loads(attempt("ip", "-j", "-4", "route", "show", "default", default="[]") or "[]")
    except ValueError:
        routes = []
    best = min(routes, key=lambda r: r.get("metric", 0), default={})
    return best.get("dev", ""), best.get("gateway", "")


def split_address(text):
    """An address and port as ss prints them."""
    host, port = text.rsplit(":", 1)
    host = host.split("%")[0].strip("[]")
    return host.removeprefix("::ffff:"), port


def is_local(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def address(text, name="Address"):
    try:
        return str(ipaddress.ip_address((text or "").strip()))
    except ValueError:
        raise ToolError(f"{name} must be an IP address, such as 192.168.1.20") from None


def host_name(text):
    """A checked host name in the form DNS uses."""
    text = (text or "").strip().rstrip(".").lower()
    try:
        text = text.encode("idna").decode() if not text.isascii() else text
    except UnicodeError:
        raise ToolError("That is not a valid name") from None
    if len(text) > 253 or not re.fullmatch(r"(?!-)[a-z0-9_-]{1,63}(\.(?!-)[a-z0-9_-]{1,63})*", text):
        raise ToolError("That is not a valid name")
    return text


@functools.lru_cache(maxsize=1)
def makers():
    found = {}
    try:
        with open("/usr/share/hwdata/oui.txt", errors="replace") as file:
            for line in file:
                if "(hex)" in line:
                    code, name = line.split("(hex)")
                    found[code.strip().replace("-", ":").lower()] = name.strip()
    except OSError:
        pass
    return found


def maker(mac):
    if not mac:
        return ""
    # Phones and laptops often make up an address for each network.
    return "Private address" if int(mac[:2], 16) & 2 else makers().get(mac[:8].lower(), "Unknown maker")
