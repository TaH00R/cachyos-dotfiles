"""DNS diagnostics: ask several servers the same question and compare."""

import ipaddress
import re
import shlex
from concurrent.futures import ThreadPoolExecutor

from common import ToolError, action, attempt, column, options, row, run
from netinfo import default_route, host_name

PUBLIC = [("Cloudflare", "1.1.1.1"), ("Google", "8.8.8.8"), ("Quad9", "9.9.9.9")]
TYPES = {"Address (A)": "A", "IPv6 (AAAA)": "AAAA", "Mail (MX)": "MX", "Text (TXT)": "TXT", "Name servers (NS)": "NS",
         "Alias (CNAME)": "CNAME"}
CODES = {"NXDOMAIN": "Name does not exist", "SERVFAIL": "Server failed", "REFUSED": "Refused"}


def servers():
    """This computer's resolver, the network's own servers, then public ones."""
    found = [("This computer", "127.0.0.53")]
    device, _ = default_route()
    out = attempt("resolvectl", "dns", device) if device else ""
    for server in re.findall(r"[0-9a-fA-F:.]{3,}", out.split(":", 1)[-1]):
        try:
            ipaddress.ip_address(server)
        except ValueError:
            continue
        if server not in {s for _, s in found + PUBLIC}:
            found.append(("Your network", server))
    return found + PUBLIC


def question(text, kind):
    try:
        return ["-x", str(ipaddress.ip_address(text.strip()))]
    except ValueError:
        return ["-q", host_name(text), "-t", kind]


def ask(server, query):
    out = attempt("dig", f"@{server}", *query, "+time=2", "+tries=1", "+noall", "+answer", "+comments", "+stats",
                  timeout=8, ok=None)
    status, took = re.search(r"status: (\w+)", out), re.search(r"Query time: (\d+)", out)
    answers = [line.split(None, 4) for line in out.splitlines() if line and not line.startswith(";")]
    return (status[1] if status else "", int(took[1]) if took else 0, [a for a in answers if len(a) == 5],
            " ad" in (re.search(r"flags:([^;]*)", out) or [""])[0])


def load(opts):
    kind = opts.get("kind") if opts.get("kind") in TYPES else list(TYPES)[0]
    page = {
        "inputs": [{"id": "name", "label": "Name or address", "value": opts.get("name", "")}],
        "selects": [{"id": "kind", "options": list(TYPES), "value": kind}],
        "columns": [column("name", "Server", 130), column("server", "Address", 150), column("state", "Result", 160),
                    column("time", "Time", 70, right=True), column("answer", "Answer")],
        "actions": {"flush": action("Clear DNS cache"), "trace": action("Trace from the root"),
                    "status": action("Show DNS setup")},
        "toolbar": ["trace", "flush", "status"] if opts.get("name") else ["flush", "status"], "filters": [], "rows": [],
        "empty": "Type a name such as archlinux.org. Your own servers and three public ones are asked for it."}
    if not opts.get("name"):
        return page
    query = question(opts["name"], TYPES[kind])
    asked = servers()
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda s: ask(s[1], query), asked))
    for (name, server), (status, took, answers, signed) in zip(asked, results):
        text = ", ".join(a[4] for a in answers)
        good = status == "NOERROR"
        page["rows"].append(row(
            server, {"name": name, "server": server, "time": f"{took} ms" if status else "", "answer": text,
                     "state": ("Answered" + (", verified" if signed else "") if answers else "No such record") if good
                     else CODES.get(status, status) or "No reply"},
            {"time": took}, "ok" if good and answers else "warn" if status else "bad"))
    own, public = results[:-3], results[-3:]
    works, others = any(r[0] == "NOERROR" for r in own), any(r[0] == "NOERROR" for r in public)
    verdict = "Your DNS works" if own[0][0] == "NOERROR" and own[0][2] else \
        "The name does not exist" if all(r[0] in ("NXDOMAIN", "") for r in results) and any(r[0] for r in results) else \
        "Your DNS fails but public servers answer: change DNS on the Connections page" if others and not works else \
        "No server answers: check the connection itself" if not works and not others else "There is no such record"
    page["summary"] = verdict
    return page


def detail(id):
    opts = options()
    kind = TYPES.get(opts.get("kind"), "A")
    status, took, answers, signed = ask(id, question(opts.get("name") or "", kind))
    return {"lines": [["Server", id], ["Status", status or "No reply"], ["Verified with DNSSEC", "Yes" if signed else "No"]]
            + [[f"{a[3]}, kept for {a[1]} s", a[4]] for a in answers]}


def act(name, id, form):
    if name == "flush":
        run("resolvectl", "flush-caches", timeout=60)
        return "The DNS cache is empty"
    if name == "status":
        return {"message": "This is your DNS setup", "title": "DNS setup", "output": run("resolvectl", "status", "--no-pager")}
    if name == "trace":
        query = question(options().get("name") or "", TYPES.get(options().get("kind"), "A"))
        return {"message": "Traced", "title": "From the root servers down",
                "output": run("dig", *query, "+trace", "+nodnssec", "+time=3", "+tries=1", timeout=60, ok=None).strip()}
    raise ToolError("Unknown action")
