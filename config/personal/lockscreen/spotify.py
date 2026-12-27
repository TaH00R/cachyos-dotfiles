import subprocess
import sys
from html import escape

def query(*args):
    try:
        result = subprocess.run(
            ["playerctl", "--player=spotify", *args],
            capture_output=True,
            text=True,
            timeout=1
        )

        if result.returncode == 0:
            return result.stdout.strip()

    except (OSError, subprocess.TimeoutExpired):
        pass

    return ""

def clean(value, limit):
    value = " ".join(value.split())

    if len(value) > limit:
        value = value[:limit - 1] + "…"

    return escape(value)

status = query("status")

if status != "Playing":
    sys.exit(0)

field = sys.argv[1] if len(sys.argv) > 1 else "title"

if field == "title":
    print(clean(query("metadata", "xesam:title"), 48))
elif field == "artist":
    print(clean(query("metadata", "xesam:artist"), 48))
elif field == "status":
    print("NOW PLAYING")
