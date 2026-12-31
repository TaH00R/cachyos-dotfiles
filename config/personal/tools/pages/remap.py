"""Make one key act as another, through your own keyboard layout file."""

from common import ToolError, action, attempt, column, field, row, run
from hypr import XKB, change_or_undo, load_state, write

# Name -> position on the keyboard, and what it types.
KEYS = {
    "Caps Lock": ("CAPS", "Caps_Lock"), "Esc": ("ESC", "Escape"), "Tab": ("TAB", "Tab"), "Enter": ("RTRN", "Return"),
    "Backspace": ("BKSP", "BackSpace"), "Space": ("SPCE", "space"), "Delete": ("DELE", "Delete"), "Insert": ("INS", "Insert"),
    "Home": ("HOME", "Home"), "End": ("END", "End"), "Page Up": ("PGUP", "Prior"), "Page Down": ("PGDN", "Next"),
    "Up": ("UP", "Up"), "Down": ("DOWN", "Down"), "Left": ("LEFT", "Left"), "Right": ("RGHT", "Right"),
    "Left Ctrl": ("LCTL", "Control_L"), "Right Ctrl": ("RCTL", "Control_R"), "Left Alt": ("LALT", "Alt_L"),
    "Right Alt": ("RALT", "Alt_R"), "Left Shift": ("LFSH", "Shift_L"), "Right Shift": ("RTSH", "Shift_R"),
    "Win": ("LWIN", "Super_L"), "Right Win": ("RWIN", "Super_R"), "Menu": ("COMP", "Menu"), "Print": ("PRSC", "Print"),
    "Scroll Lock": ("SCLK", "Scroll_Lock"), "Pause": ("PAUS", "Pause"), "Num Lock": ("NMLK", "Num_Lock"),
    **{f"F{n}": (f"FK{n:02}", f"F{n}") for n in range(1, 13)},
    **{c.upper(): (code, c) for line, letters in (("AD", "qwertyuiop"), ("AC", "asdfghjkl"), ("AB", "zxcvbnm"))
       for n, c in enumerate(letters, 1) for code in [f"{line}{n:02}"]},
}
TARGETS = {**{name: symbol for name, (_, symbol) in KEYS.items()}, "Nothing": "NoSymbol",
           "Volume up": "XF86AudioRaiseVolume", "Volume down": "XF86AudioLowerVolume", "Mute": "XF86AudioMute",
           "Play or pause": "XF86AudioPlay", "Next track": "XF86AudioNext", "Previous track": "XF86AudioPrev"}
MODIFIERS = {"Control": "Control", "Alt": "Mod1", "Shift": "Shift", "Super": "Mod4", "Caps": "Lock", "Num": "Mod2"}

ACTIONS = {
    "add": action("Remap a key", form=[
        field("key", "This key", options=list(KEYS)), field("to", "Acts as", options=list(TARGETS)),
        field("swap", "And the other way round", options=["No", "Yes"], value="No")]),
    "remove": action("Remove"), "clear": action("Remove all", "Put every key back?", True),
}


def layout(remap):
    """The keyboard rules: %S is the system's own folder."""
    lines = ["partial modifier_keys", 'xkb_symbols "remap" {']
    for name, target in remap.items():
        code, symbol = KEYS[name][0], TARGETS[target]
        letter = len(symbol) == 1 and symbol.isalpha()
        kind = 'type = "ALPHABETIC", ' if letter else 'type = "ONE_LEVEL", '
        symbols = f"[ {symbol}, {symbol.upper()} ]" if letter else f"[ {symbol} ]"
        lines.append(f"    replace key <{code}> {{ {kind}symbols[Group1] = {symbols} }};")
        if modifier := MODIFIERS.get(symbol.split("_")[0]) if "_" in symbol else None:
            lines.append(f"    modifier_map {modifier} {{ <{code}> }};")
    rules = "! option = symbols\n  personal:remap = +personal(remap)\n\n! include %S/evdev\n"
    return "\n".join(lines) + "\n};\n", rules


def write_layout(remap):
    symbols, rules = layout(remap)
    own = XKB / "rules/evdev"
    if own.exists() and own.read_text() != rules:
        raise ToolError(f"{own} is already used for something else, so it is left alone")
    write(XKB / "symbols/personal", symbols)
    write(own, rules)


def apply(remap):
    before = load_state()["remap"]
    base = str(load_state()["settings"].get("input:kb_options", ""))
    write_layout(remap)
    try:  # A layout that can't be read would leave the keyboard dead.
        run("xkbcli", "compile-keymap", "--options", ",".join(filter(None, [base, "personal:remap"])))
    except ToolError:
        write_layout(before)
        raise ToolError("That combination does not make a working keyboard") from None

    def change(state):
        state["remap"] = remap
    try:
        # Hyprland rereads the file only when its options change.
        def off(state):
            state["remap"] = {}
        from hypr import edit_state
        if before and remap:
            edit_state(off)
        result = change_or_undo(change, "Try your keys now. Keep this keyboard layout?")
    except ToolError:
        write_layout(before)
        edit_state(lambda state: state.__setitem__("remap", before))
        raise
    if result == "Undone":
        write_layout(before)
        if before:
            edit_state(off)
        edit_state(lambda state: state.__setitem__("remap", before))
    return result


def load(opts):
    remap = load_state()["remap"]
    return {
        "columns": [column("name", "Key", 220), column("to", "Acts as")],
        "rows": [row(name, {"name": name, "to": target}, None, "ok", [], ["remove"]) for name, target in remap.items()],
        "actions": ACTIONS, "toolbar": ["add"] + (["clear"] if remap else []), "filters": [],
        "summary": "Works on every keyboard while you are logged in. The login screen keeps the normal keys",
        "empty": "Every key is itself",
    }


def detail(id):
    return {"lines": [["Key", id], ["Acts as", load_state()["remap"].get(id, id)]],
            "text": "Shortcuts follow the new meaning too."}


def act(name, id, form):
    remap = dict(load_state()["remap"])
    if name == "clear":
        remap = {}
    elif name == "remove":
        remap.pop(id, None)
    else:
        key, to = form.get("key"), form.get("to")
        if key not in KEYS or to not in TARGETS:
            raise ToolError("Choose both keys from the list")
        if key == to:
            raise ToolError("That key already does that")
        remap[key] = to
        if form.get("swap") == "Yes":
            if to not in KEYS:
                raise ToolError(f"{to} is not a key, so it can't be swapped")
            remap[to] = key
    return apply(remap)
