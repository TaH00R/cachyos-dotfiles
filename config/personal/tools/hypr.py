"""Shared by the desktop tools: what you changed, and the Hyprland file made from it.

desktop-tools.json holds the choices. config/desktop-tools.lua is generated from it and
loaded last, so it wins over the hand-written files without ever editing them.
"""

import copy
import fcntl
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from common import HOME, STATE, ToolError, attempt, checkpoint, run

FOLDER = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "hypr"
CHOICES, OUTPUT = FOLDER / "desktop-tools.json", FOLDER / "config/desktop-tools.lua"
XKB = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "xkb"
SCRIPTS = "~/.config/personal/scripts/"
EMPTY = {"settings": {}, "rules": {}, "binds": [], "unbinds": [], "remap": {}, "devices": {}, "monitors": {},
         "cursor": {}, "zones": {"current": "", "layouts": {}}}
KEEP_SECONDS = 15


# Talking to Hyprland

def ctl(*args):
    text = run("hyprctl", *args, "-j")
    if args == ("descriptions",):  # Text settings are printed without escaping quotes and backslashes.
        text = re.sub(r'^(\s*"(?:current|default)": )"(.*)"(,?)$', lambda m: m[1] + json.dumps(m[2]) + m[3], text, flags=re.M)
    try:
        return json.loads(text)
    except ValueError:
        raise ToolError("Hyprland gave no answer") from None


def evaluate(code):
    out = run("hyprctl", "eval", code).strip()
    if out != "ok":
        raise ToolError(out.rsplit(":1: ", 1)[-1] or "Hyprland refused")


def dispatch(name, **args):
    evaluate(f"hl.dispatch(hl.dsp.{name}({lua(args)}))")


def windows():
    return [w for w in ctl("clients") if w["mapped"] and w["class"]]


def window(address):
    found = next((w for w in windows() if w["address"] == address), None)
    if not found:
        raise ToolError("That window is closed")
    return found


# Lua

def lua(value):
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return f"{value:g}" if isinstance(value, float) else str(value)
    if isinstance(value, (list, tuple)):
        return "{ " + ", ".join(map(lua, value)) + " }"
    if isinstance(value, dict):
        return "{ " + ", ".join(
            (key if re.fullmatch(r"[A-Za-z_]\w*", key) else f"[{lua(key)}]") + f" = {lua(item)}"
            for key, item in value.items()) + " }"
    text = str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\0", "")
    return f'"{text}"'


def pattern(app):
    """A name as a match for the whole class or title; * stands for anything."""
    return "^(" + ".*".join(re.escape(part).replace("\\-", "-").replace("\\ ", " ") for part in app.split("*")) + ")$"


def settings_table(settings):
    tree = {}
    for name, value in settings.items():
        *above, last = name.replace("-", "_").replace(":", ".").split(".")
        spot = tree
        for part in above:
            spot = spot.setdefault(part, {})
        spot[last] = value
    return tree


OPENS = {"Floating": {"float": True}, "Tiled": {"tile": True}, "Maximised": {"maximize": True}, "Fullscreen": {"fullscreen": True}}


def rule_effects(rule):
    effects = dict(OPENS.get(rule.get("open"), {}))
    if rule.get("size"):
        effects["size"] = rule["size"]
    if rule.get("position"):
        effects.update({"center": True} if rule["position"] == "centre" else {"move": rule["position"]})
    if rule.get("workspace"):
        effects["workspace"] = rule["workspace"]
    if rule.get("pin"):
        effects.update(float=True, pin=True)
    if rule.get("opacity"):
        effects["opacity"] = f"{rule['opacity']:g} override"
    return effects


def bind_line(bind):
    action = bind["action"]
    if "command" in action:
        call = f"hl.dsp.exec_cmd({lua(action['command'])})"
    else:
        call = f"hl.dsp.{action['call']}({', '.join(map(lua, action['args']))})"
    extra = {**bind.get("options", {}), **({"description": bind["about"]} if bind.get("about") else {})}
    return f"hl.bind({lua(bind['keys'])}, {call}, {lua(extra)})"


def generate(state):
    out = ["-- Made by Desktop tools from desktop-tools.json. Changes made here by hand are lost.", ""]
    if state["settings"] or state["remap"]:
        values = dict(state["settings"])
        if state["remap"]:
            values["input:kb_options"] = ",".join(filter(None, [str(values.get("input:kb_options", "")), "personal:remap"]))
        out += [f"hl.config({lua(settings_table(values))})", ""]
    for name, spec in state["devices"].items():
        out.append(f"hl.device({lua({'name': name, **spec})})")
    off = [name for name, spec in state["monitors"].items() if spec.get("disabled")]
    if off:  # A screen that is turned off must come back when no other one is left.
        out.append("local off = " + lua({name: True for name in off}) + "\nlocal another = false\n"
                   "for _, screen in ipairs(hl.get_monitors({ all = true })) do\n"
                   '    another = another or not off[screen.name] and screen.name ~= "FALLBACK"\nend')
    for name, spec in state["monitors"].items():
        on = {"mode": "preferred", "position": "auto", "scale": "auto", **{k: v for k, v in spec.items() if k not in ("disabled", "colour_only")}}
        out.append((f"hl.monitor(another and {lua({'output': name, 'disabled': True})} or " if name in off else "hl.monitor(")
                   + lua({"output": name, **on}) + ")")
    if off:
        out.append('for _, event in ipairs({ "monitor.added", "monitor.removed" }) do\n'
                   '    hl.on(event, function() hl.exec_cmd("sleep 1; hyprctl reload") end)\nend')
    if state["cursor"]:
        theme, size = state["cursor"]["theme"], state["cursor"]["size"]
        out += [f'hl.env("XCURSOR_THEME", {lua(theme)})', f'hl.env("XCURSOR_SIZE", "{size}")',
                'hl.on("hyprland.start", function()\n    hl.exec_cmd('
                + lua(f"sleep 2; hyprctl setcursor {theme} {size}") + ")\nend)"]
    for rule in state["rules"].values():
        match = {key: pattern(rule[name]) for key, name in (("class", "app"), ("title", "title")) if rule.get(name)}
        out.append(f"hl.window_rule({lua({'match': match, **rule_effects(rule)})})")
    out += [f"hl.unbind({lua(keys)})" for keys in state["unbinds"]]
    out += [bind_line(bind) for bind in state["binds"]]
    return "\n".join(out) + "\n"


# Saving

def load_state():
    state = copy.deepcopy(EMPTY)
    try:
        state.update(json.loads(CHOICES.read_text()))
    except FileNotFoundError:
        pass
    except ValueError:
        raise ToolError(f"{CHOICES} is damaged. Undo it with git, or delete it to start over.") from None
    return state


def verify(text):
    """Let Hyprland itself read the new file, without applying it."""
    with tempfile.NamedTemporaryFile("w", suffix=".lua") as file:
        file.write(text)
        file.flush()
        out = run("Hyprland", "--verify-config", "-c", file.name, ok=None, timeout=30)
    result = out.rsplit("Config parsing result:", 1)[-1].strip()
    if result != "config ok":
        line = next((l for l in result.splitlines() if l.strip()), "Hyprland does not accept this")
        raise ToolError(re.sub(r"^.*?\.lua:\d+: ", "", line)[:300])


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.new")
    temporary.write_text(text)
    temporary.replace(path)


def reload():
    run("hyprctl", "reload")
    return attempt("hyprctl", "configerrors").strip()


def edit_state(change, apply=True):
    """change(state) edits the choices. They are checked, saved and applied, or left as they were."""
    STATE.mkdir(parents=True, exist_ok=True)
    with open(STATE / "desktop.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load_state()
        change(state)
        text = generate(state)
        old = [(path, path.read_text() if path.exists() else None) for path in (CHOICES, OUTPUT)]
        same = old[1][1] == text
        if not same:
            verify(text)
        before = "" if same or not apply else attempt("hyprctl", "configerrors").strip()
        write(CHOICES, json.dumps(state, indent=2, ensure_ascii=False) + "\n")
        write(OUTPUT, text)
        if same or not apply:
            return
        errors = reload()
        if errors and errors != before:
            for path, content in old:
                write(path, content) if content is not None else path.unlink()
            reload()
            raise ToolError(f"Hyprland refused it, so nothing changed: {errors[:300]}")


def keep(question, undo):
    """Undo a change that could lock you out, unless it is confirmed in time."""
    checkpoint("Waiting for you to confirm")
    done = subprocess.run(["zenity", "--question", "--title=Desktop tools", f"--text={question}", "--ok-label=Keep",
                           "--cancel-label=Undo", f"--timeout={KEEP_SECONDS}"], capture_output=True, stdin=subprocess.DEVNULL)
    if done.returncode == 0:
        return "Saved"
    undo()
    return "Undone"


def change_or_undo(change, question):
    before = load_state()
    edit_state(change)

    def undo():
        def back(state):
            state.clear()
            state.update(before)
        edit_state(back)

    return keep(question, undo)


# The hand-written files

def written():
    """Window rules and shortcuts from your own files, with where each is written."""
    out = run("lua", str(Path(__file__).with_name("read_hypr.lua")), str(FOLDER))
    return json.loads(out)


MODS = {"super": "SUPER", "win": "SUPER", "mod4": "SUPER", "logo": "SUPER", "ctrl": "CTRL", "control": "CTRL",
        "shift": "SHIFT", "alt": "ALT", "mod1": "ALT"}
ORDER = ["SUPER", "CTRL", "ALT", "SHIFT"]


def normal(keys):
    """The same text for the same shortcut, however it was written."""
    parts = [part.strip() for part in keys.split("+") if part.strip()]
    mods = {MODS[part.lower()] for part in parts[:-1] if part.lower() in MODS}
    key = parts[-1] if parts else ""
    if code := re.fullmatch(r"code:(\d+)", key):
        number = int(code[1])
        key = str((number - 9) % 10) if 10 <= number <= 19 else key
    return " + ".join([mod for mod in ORDER if mod in mods] + [key if ":" in key else key.upper() if len(key) == 1 else key])


def set_rule(app, title="", **changes):
    """Merge into the one rule kept for each app and title; an empty rule goes away."""
    def change(state):
        key = f"{app}|{title}"
        rule = {**state["rules"].get(key, {"app": app, "title": title}), **changes}
        rule = {k: v for k, v in rule.items() if v not in (None, "", False) or k in ("app", "title")}
        if set(rule) - {"app", "title"}:
            state["rules"][key] = rule
        else:
            state["rules"].pop(key, None)
    edit_state(change)


def workspace_name(text, silent=False):
    text = (text or "").strip()
    if not text:
        return ""
    if not re.fullmatch(r"[1-9]\d{0,3}|(name|special):[\w-]{1,40}", text):
        raise ToolError("Give a workspace number, name:something, or special:something for a hidden one")
    return text + (" silent" if silent else "")
