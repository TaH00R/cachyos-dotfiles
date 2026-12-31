"""Speed test against Cloudflare, with a history of results."""

import http.client
import json
import os
import statistics
import threading
import time

from common import STATE, ToolError, action, attempt, checkpoint, column, row, when
from netinfo import default_route

HOST, LOG, SECONDS, STREAMS = "speed.cloudflare.com", STATE / "speed.json", 8, 4
HEADERS = {"User-Agent": "Mozilla/5.0"}


def past():
    try:
        return json.loads(LOG.read_text())
    except (OSError, ValueError):
        return []


def store(items):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(items[-300:]))


def delay(tries):
    """Milliseconds for one small answer on an open connection, several times."""
    link, times = http.client.HTTPSConnection(HOST, timeout=8), []
    try:
        for index in range(tries + 1):
            checkpoint()
            start = time.perf_counter()
            link.request("GET", "/__down?bytes=0", headers=HEADERS)
            link.getresponse().read()
            if index:  # The first one includes setting up the connection.
                times.append((time.perf_counter() - start) * 1000)
    finally:
        link.close()
    return times


def measure(upload):
    """Megabits per second over several connections at once."""
    counts, stop, errors = [0] * STREAMS, threading.Event(), []
    block = os.urandom(1 << 16)

    def work(index):
        link = http.client.HTTPSConnection(HOST, timeout=8)
        try:
            while not stop.is_set():
                if upload:
                    total = 8 << 20
                    link.putrequest("POST", "/__up")
                    for key, value in {**HEADERS, "Content-Length": str(total)}.items():
                        link.putheader(key, value)
                    link.endheaders()
                    for _ in range(total // len(block)):
                        if stop.is_set():
                            return
                        link.send(block)
                        counts[index] += len(block)
                    link.getresponse().read()
                else:
                    link.request("GET", "/__down?bytes=25000000", headers=HEADERS)
                    answer = link.getresponse()
                    if answer.status != 200:
                        raise OSError(f"The server answered {answer.status}")
                    while piece := answer.read(1 << 16):
                        counts[index] += len(piece)
                        if stop.is_set():
                            return
        except (OSError, http.client.HTTPException) as error:
            errors.append(str(error))
        finally:
            link.close()

    threads = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(STREAMS)]
    for thread in threads:
        thread.start()
    begin = mark = time.monotonic()
    base, busy = 0, []
    try:
        while (now := time.monotonic()) - begin < SECONDS:
            time.sleep(0.25)
            if mark == begin and now - begin > 1.5:  # Leave out the slow start.
                mark, base = time.monotonic(), sum(counts)
            speed = (sum(counts) - base) * 8 / 1e6 / max(time.monotonic() - mark, 0.1)
            checkpoint(f"{'Upload' if upload else 'Download'}: {speed:.0f} Mbit/s")
            if not any(t.is_alive() for t in threads):
                break
        result = (sum(counts) - base) * 8 / 1e6 / max(time.monotonic() - mark, 0.1)
    finally:
        stop.set()
    if errors and not sum(counts):
        raise ToolError(f"The test could not run: {errors[0]}")
    return result, sum(counts)


def load(opts):
    log = past()
    cards = []
    if log:
        for key, name, unit in (("down", "Download", "Mbit/s"), ("up", "Upload", "Mbit/s"), ("delay", "Delay", "ms")):
            points = [item[key] for item in log][-60:]
            cards.append({"name": name, "value": f"{points[-1]:.0f} {unit}",
                          "detail": f"Usually {statistics.median(points):.0f} {unit}", "history": points, "top": max(*points, 1)})
    return {
        **({"cards": cards} if cards else {}),
        "columns": [column("name", "When"), column("network", "Network", 180), column("down", "Download", 130, right=True),
                    column("up", "Upload", 130, right=True), column("delay", "Delay", 90, right=True),
                    column("jitter", "Variation", 90, right=True), column("used", "Data used", 100, right=True)],
        "rows": [row(str(item["at"]), {
            "name": when(item["at"]), "network": item["network"], "down": f"{item['down']:.1f} Mbit/s",
            "up": f"{item['up']:.1f} Mbit/s", "delay": f"{item['delay']:.0f} ms", "jitter": f"{item['jitter']:.0f} ms",
            "used": f"{item['used'] / 1e6:.0f} MB"},
            {"name": item["at"], "down": item["down"], "up": item["up"], "delay": item["delay"]}, "", [], ["drop"])
            for item in log],
        "actions": {"start": action("Start test", "Measure your speed against Cloudflare's servers? It takes about 20 "
                                    "seconds and uses as much data as fits: about 200 MB at 100 Mbit/s."),
                    "drop": action("Remove result")},
        "toolbar": ["start"], "order": ["name", True], "filters": [],
        "summary": "Close downloads and video first for a fair result", "empty": "No tests yet",
    }


def detail(id):
    return {"lines": [["Tested", when(float(id))]]}


def act(name, id, form):
    if name == "drop":
        store([item for item in past() if str(item["at"]) != id])
        return "Removed"
    if name != "start":
        raise ToolError("Unknown action")
    device, _ = default_route()
    checkpoint("Measuring delay")
    try:
        times = delay(8)
    except (OSError, http.client.HTTPException) as error:
        raise ToolError(f"The test server can't be reached: {error}") from None
    down, got = measure(False)
    up, sent = measure(True)
    network = attempt("nmcli", "-g", "GENERAL.CONNECTION", "device", "show", device).strip() if device else ""
    store([*past(), {"at": round(time.time(), 2), "network": network or device, "down": down, "up": up,
                     "delay": statistics.median(times), "jitter": statistics.pstdev(times), "used": got + sent}])
    return f"Download {down:.0f}, upload {up:.0f} Mbit/s"
