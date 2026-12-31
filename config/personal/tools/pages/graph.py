"""How sound and video flow between programs and devices, in PipeWire."""

import json

from common import ToolError, action, attempt, column, field, row, run

KINDS = {"Audio/Sink": "Output", "Audio/Source": "Input", "Stream/Output/Audio": "Playing", "Stream/Input/Audio": "Recording",
         "Video/Source": "Camera or screen", "Stream/Input/Video": "Watching video", "Stream/Output/Video": "Sending video",
         "Midi/Bridge": "Music keyboards", "Audio/Source/Virtual": "Input", "Audio/Duplex": "Input and output"}
STATES = {"running": "Active", "idle": "Waiting", "suspended": "Asleep", "error": "Error", "creating": "Starting"}


def read():
    """Nodes, ports and links by number, and the clock settings."""
    nodes, ports, links, clock = {}, {}, {}, {}
    for item in json.loads(run("pw-dump")):
        kind, info = item["type"].rsplit(":", 1)[-1], item.get("info") or {}
        if kind == "Node":
            nodes[item["id"]] = info
        elif kind == "Port":
            ports[item["id"]] = info
        elif kind == "Link":
            links[item["id"]] = info
        elif kind == "Metadata" and item["props"].get("metadata.name") == "settings":
            clock = {m["key"]: m["value"] for m in item["metadata"]}
    return nodes, ports, links, clock


def title(info):
    p = info["props"]
    return p.get("node.description") or p.get("application.name") or p.get("node.nick") or p.get("node.name") or "Unnamed"


def names(nodes):
    """Unique name -> number."""
    found = {}
    for id, info in nodes.items():
        name = title(info)
        found[f"{name} ({id})" if name in found else name] = id
    return found


def ends(ports, node, direction):
    return {id: p for id, p in ports.items() if p["props"].get("node.id") == node and p["direction"] == direction
            and not p["props"].get("port.monitor")}


def load(opts):
    nodes, ports, links, clock = read()
    pairs = {}
    for id, link in links.items():
        pairs.setdefault((link["output-node-id"], link["input-node-id"]), []).append(id)
    rows = []
    takers = [n for n, i in names(nodes).items() if ends(ports, i, "input")]
    for id, info in nodes.items():
        props = info["props"]
        to = [title(nodes[b]) for a, b in pairs if a == id and b in nodes]
        source = [title(nodes[a]) for a, b in pairs if b == id and a in nodes]
        rows.append(row(
            f"node:{id}", {"name": title(info), "kind": KINDS.get(props.get("media.class"), "Timer" if "Driver" in props.get("node.name", "")
                                                                 else props.get("media.class", "Other")),
                           "from": ", ".join(source), "to": ", ".join(to), "state": STATES.get(info["state"], info["state"])},
            None, "ok" if info["state"] == "running" else "bad" if info["state"] == "error" else "muted" if not to and not source else "",
            ["node"] + (["busy"] if to or source else []), ["connect"] if ends(ports, id, "output") else []))
    for (a, b), ids in pairs.items():
        if a in nodes and b in nodes:
            rows.append(row(f"link:{a}:{b}", {"name": f"{title(nodes[a])} → {title(nodes[b])}", "kind": "Connection", "from": title(nodes[a]),
                                              "to": title(nodes[b]), "state": STATES.get("running") if links[ids[0]]["state"] == "active" else "Waiting"},
                            None, "ok" if links[ids[0]]["state"] == "active" else "", ["link"], ["cut"]))
    force, rate = int(clock.get("clock.force-quantum", 0)), int(clock.get("clock.rate", 48000))
    size = force or int(clock.get("clock.quantum", 1024))
    return {
        "columns": [column("name", "Name"), column("kind", "Kind", 140), column("from", "Gets sound from", 200),
                    column("to", "Sends sound to", 200), column("state", "State", 90)],
        "rows": rows, "refresh": 2500, "order": ["name", False],
        "filters": [["node", "Everything"], ["busy", "Connected"], ["link", "Connections"]],
        "actions": {"connect": action("Connect to", form=[field("to", "Send its sound to", options=takers)]),
                    "cut": action("Disconnect", "Disconnect {name}?"),
                    "buffer": action("Buffer size", form=[field("size", "Samples", options=["Automatic", "128", "256", "512", "1024", "2048"])]),
                    "health": action("Check for dropouts")},
        "toolbar": ["buffer", "health"],
        "summary": f"{rate / 1000:g} kHz, {size} samples{' (fixed)' if force else ''}: {size / rate * 1000:.0f} ms delay",
    }


def detail(id):
    nodes, ports, links, _ = read()
    kind, *rest = id.split(":")
    if kind == "link":
        a, b = map(int, rest)
        lines = [f"{ports[l['output-port-id']]['props']['port.name']} → {ports[l['input-port-id']]['props']['port.name']}"
                 for l in links.values() if (l["output-node-id"], l["input-node-id"]) == (a, b)]
        return {"lines": [["Channels", str(len(lines))]], "text": "\n".join(lines)}
    if int(rest[0]) not in nodes:
        raise ToolError("That is gone")
    info = nodes[int(rest[0])]
    p = info["props"]
    wanted = (("Internal name", "node.name"), ("Program", "application.process.binary"), ("Process", "application.process.id"),
              ("Playing", "media.name"), ("Asked delay", "node.latency"))
    text = [f"{'in ' if port['direction'] == 'input' else 'out'} {port['props'].get('port.name', '')}"
            for port in ports.values() if port["props"].get("node.id") == int(rest[0])]
    return {"lines": [["Number", rest[0]]] + [[n, str(p[k])] for n, k in wanted if p.get(k)]
            + ([["Error", info["error"]]] if info.get("error") else []), "text": "\n".join(text)}


def act(name, id, form):
    if name == "buffer":
        size = form.get("size")
        if size not in ("Automatic", "128", "256", "512", "1024", "2048"):
            raise ToolError("Choose a size")
        run("pw-metadata", "-n", "settings", "0", "clock.force-quantum", "0" if size == "Automatic" else size)
        return "Automatic" if size == "Automatic" else "Set until you log out. Small sizes may crackle"
    if name == "health":
        out = attempt("pw-top", "-b", "-n", "3", timeout=12)
        last = out[out.rfind("S   ID"):].splitlines()
        return {"message": "Checked", "title": "ERR counts dropouts since each one started", "output": "\n".join(l.rstrip() for l in last)}
    nodes, ports, links, _ = read()
    kind, *rest = id.split(":")
    if name == "cut" and kind == "link":
        a, b = map(int, rest)
        found = [i for i, l in links.items() if (l["output-node-id"], l["input-node-id"]) == (a, b)]
        for link in found:
            run("pw-link", "-d", str(link))
        return "Disconnected" if found else "It was disconnected already"
    if name == "connect" and kind == "node":
        target = names(nodes).get(form.get("to"))
        out, into = ends(ports, int(rest[0]), "output"), ends(ports, target, "input") if target else {}
        if not out or not into:
            raise ToolError("Choose where to send it")
        have = {(l["output-port-id"], l["input-port-id"]) for l in links.values()}
        channel = lambda p: p["props"].get("audio.channel")
        made = 0
        for n, (o, port) in enumerate(out.items()):
            same = [i for i, q in into.items() if channel(q) == channel(port)]
            # Mono goes to every channel; otherwise left to left and right to right.
            for i in list(into) if len(out) == 1 else same or [list(into)[n % len(into)]]:
                if (o, i) not in have:
                    run("pw-link", str(o), str(i))
                    made += 1
        return "Connected" if made else "They are connected already"
    raise ToolError("Unknown action")
