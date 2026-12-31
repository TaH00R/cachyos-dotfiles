"""Record the screen, a window or an area."""

import re
import subprocess
import time
from pathlib import Path

from common import HOME, ToolError, action, attempt, changeable, column, field, launch, row, short, show, size, trash, when
from recorder import LAST, QUALITY, SOUNDS, active, folder, settings, stop

COMMAND = "~/.config/personal/tools/recorder.py toggle"
WORKER = str(HOME / ".config/personal/tools/recorder.py")
lengths = {}


def length(path):
    key = (str(path), path.stat().st_mtime)
    if key not in lengths:
        out = attempt("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path))
        lengths[key] = float(out) if re.fullmatch(r"[\d.]+\s*", out) else 0
    return lengths[key]


def spell(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02}"


def load(opts):
    from hypr import load_state, normal
    now, s = active(), settings()
    files = sorted((p for p in folder().glob("*.*") if p.suffix in (".mp4", ".ts", ".gif")), key=lambda p: -p.stat().st_mtime)[:200] \
        if folder().is_dir() else []
    rows = [row(p.name, {"name": p.stem, "kind": p.suffix[1:].upper(), "length": spell(length(p)), "size": size(p.stat().st_size),
                         "at": when(p.stat().st_mtime)},
                {"at": p.stat().st_mtime, "size": p.stat().st_size, "length": length(p)}, "", [],
                ["play", "show"] + (["gif"] if p.suffix == ".mp4" else []) + ["trash"]) for p in files
            if not now or p.stem != Path(now["file"]).stem]
    keys = [normal(b["keys"]) for b in load_state()["binds"] if b["action"].get("command") == COMMAND]
    if now:
        state = f"Recording: {spell(time.time() - now['started'])}" if now["started"] else "Choose what to record"
    else:
        state = f"Saved in {short(folder())}" + (f". {keys[0]} starts and stops" if keys else "")
    return {
        "columns": [column("name", "Recording"), column("kind", "Kind", 60), column("length", "Length", 80, right=True),
                    column("size", "Size", 90, right=True), column("at", "Made", 130)],
        "rows": rows, "order": ["at", True], "filters": [], "refresh": 1000 if now else 4000, "activate": ["play"], "summary": state,
        "actions": {"start": action("Record", form=[
            field("sound", "Sound", options=list(SOUNDS), value=s["sound"]), field("fps", "Pictures per second", options=["30", "60"], value=s["fps"]),
            field("pointer", "Show the pointer", options=["Yes", "No"], value=s["pointer"]),
            field("quality", "Quality", options=list(QUALITY), value=s["quality"])]),
            "stop": action("Stop"), "play": action("Play"), "show": action("Show in folder"),
            "gif": action("Make a GIF", "Make a GIF of {name}? It has no sound, and only the first 30 seconds are used."),
            "trash": action("Move to trash", "Move {name} to the trash?", True),
            "key": action("Set shortcut", form=[field("keys", "Keys to start and stop", "SUPER + SHIFT + R")])},
        "toolbar": ["stop"] if now else ["start", "key"], "empty": "No recordings yet",
    }


def path_of(id):
    path = folder() / id
    if path.parent != folder() or "/" in id or not path.is_file():
        raise ToolError("That recording is gone")
    return path


def detail(id):
    return {"lines": [["File", short(path_of(id))]]}


def act(name, id, form):
    import json
    if name == "stop":
        stop()
        return "Saving"
    if name == "start":
        if form.get("sound") not in SOUNDS or form.get("fps") not in ("30", "60") or form.get("quality") not in QUALITY:
            raise ToolError("Choose from the lists")
        if active():
            raise ToolError("A recording is running already")
        LAST.parent.mkdir(parents=True, exist_ok=True)
        LAST.write_text(json.dumps({k: form.get(k) for k in ("sound", "fps", "pointer", "quality")}))
        launch(WORKER, "start")
        return "Choose what to record"
    if name == "key":
        from hypr import edit_state, load_state, normal
        from pages.shortcuts import checked, from_files
        keys = checked(form.get("keys"))
        if normal(keys) in from_files() and normal(keys) not in map(normal, load_state()["unbinds"]):
            raise ToolError("Those keys are in use already. See Shortcuts in Desktop tools.")

        def change(state):
            state["binds"] = [b for b in state["binds"] if b["action"].get("command") != COMMAND]
            state["binds"].append({"keys": keys, "action": {"command": COMMAND}, "does": "Record the screen", "value": "", "about": "Record the screen"})
        edit_state(change)
        return "Saved"
    path = path_of(id)
    if name == "play":
        launch("xdg-open", str(path))
        return "Opened"
    if name == "show":
        show(path)
        return "Shown in the file manager"
    if name == "gif":
        target = path.with_suffix(".gif")
        if target.exists():
            raise ToolError("There is a GIF of it already")
        done = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-t", "30", "-i", str(path), "-vf",
                               "fps=12,scale='min(960,iw)':-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", str(target)],
                              capture_output=True, text=True, timeout=300)
        if done.returncode:
            target.unlink(missing_ok=True)
            raise ToolError(done.stderr.strip()[-300:] or "That did not work")
        return f"Made {target.name}, {size(target.stat().st_size)}"
    if name == "trash":
        trash(changeable(str(path)))
        return "In the trash"
    raise ToolError("Unknown action")
