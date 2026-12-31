"""Bulk renamer: shows every new name first, and can undo the last run."""

import ctypes
import json
import os
import re
import time
from pathlib import Path

from common import STATE, ToolError, action, changeable, column, options, place, row, short

MODES = ["Plain text", "Pattern (regex)"]
CASES = ["Keep case", "lowercase", "UPPERCASE", "Title Case"]
KINDS = ["Files", "Folders", "Files and folders"]
NUMBERS = ["No numbers", "Number at start", "Number at end"]
LOG = STATE / "rename.json"
shown = {"key": None, "plan": []}
libc = ctypes.CDLL(None, use_errno=True)


def choice(opts, key, allowed):
    return opts.get(key) if opts.get(key) in allowed else allowed[0]


def natural(name):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", name)]


def plan(opts):
    """(old name, new name, problem) for everything in the folder."""
    folder = place(opts["path"], "folder")
    find, swap = opts.get("find") or "", opts.get("replace") or ""
    mode, case = choice(opts, "mode", MODES), choice(opts, "case", CASES)
    kind, number = choice(opts, "kind", KINDS), choice(opts, "number", NUMBERS)
    try:
        pattern = re.compile(find if mode == MODES[1] else re.escape(find)) if find else None
    except re.error as error:
        raise ToolError(f"The pattern is not valid: {error}") from None
    every = {e.name: e.is_dir(follow_symlinks=False) for e in os.scandir(folder)}
    names = sorted((n for n, is_dir in every.items() if not n.startswith(".")
                    and (kind == KINDS[2] or is_dir == (kind == KINDS[1]))), key=natural)
    # Only names that contain the text take part, so numbers count just those.
    names = [n for n in names if not pattern or pattern.search(os.path.splitext(n)[0] if not every[n] else n)]
    result, width = [], max(2, len(str(len(names))))
    for index, old in enumerate(names, 1):
        stem, ending = (old, "") if every[old] else os.path.splitext(old)
        if pattern:
            try:
                stem = pattern.sub(swap if mode == MODES[1] else lambda _: swap, stem)
            except (re.error, IndexError) as error:
                raise ToolError(f"The replacement is not valid: {error}") from None
        stem = {CASES[1]: stem.lower(), CASES[2]: stem.upper(), CASES[3]: stem.title()}.get(case, stem).strip()
        count = str(index).zfill(width)
        stem = {NUMBERS[1]: f"{count} {stem}".strip(), NUMBERS[2]: f"{stem} {count}".strip()}.get(number, stem)
        result.append([old, stem + ending, ""])
    leaving = {old for old, new, _ in result if old != new}
    taken = [new for _, new, _ in result]
    for item in result:
        old, new, _ = item
        if not os.path.splitext(new)[0] or new in (".", ".."):
            item[2] = "Name is empty"
        elif "/" in new or "\0" in new or len(os.fsencode(new)) > 255:
            item[2] = "Not a valid name"
        elif taken.count(new) > 1:
            item[2] = "Same name twice"
        elif old != new and new in every and new not in leaving:
            item[2] = "Name is taken"
    return folder, result


def signature(opts):
    return json.dumps({k: v for k, v in sorted(opts.items()) if k != "fresh"})


def load(opts):
    page = {
        "inputs": [{"id": "path", "label": "Folder", "value": opts.get("path", ""), "browse": True},
                   {"id": "find", "label": "Find", "value": opts.get("find", ""), "live": True},
                   {"id": "replace", "label": "Replace with", "value": opts.get("replace", ""), "live": True}],
        "selects": [{"id": key, "options": allowed, "value": choice(opts, key, allowed)}
                    for key, allowed in (("mode", MODES), ("case", CASES), ("number", NUMBERS), ("kind", KINDS))],
        "columns": [column("name", "Now"), column("new", "Becomes"), column("state", "", 130)],
        "actions": {"apply": action("Rename all", "Rename everything marked Will change?"),
                    "undo": action("Undo last", "Give the files from the last run their old names back?")},
        "toolbar": ["apply"] + (["undo"] if LOG.exists() else []), "rows": [],
        "filters": [["", "All"], ["change", "Will change"], ["problem", "Problems"]],
    }
    if not opts.get("path"):
        return {**page, "empty": "Choose a folder. New names show here before anything is renamed."}
    folder, result = plan(opts)
    shown.update(key=signature(opts), plan=result)
    for old, new, problem in result:
        change = old != new
        page["rows"].append(row(
            old, {"name": old, "new": new, "state": problem or ("Will change" if change else "")}, None,
            "bad" if problem else "ok" if change else "muted",
            ["problem"] if problem else ["change"] if change else []))
    changes, problems = sum(o != n for o, n, _ in result), sum(bool(p) for *_, p in result)
    page.update(plain=True, summary=f"{changes} will change" + (f", {problems} problems" if problems else ""),
                empty="No names match")
    return page


def move(folder, old, new):
    """Rename, but never over something that exists."""
    if libc.renameat2(-100, os.fsencode(folder / old), -100, os.fsencode(folder / new), 1):
        code = ctypes.get_errno()
        raise ToolError(f"Could not rename {old}: {os.strerror(code)}")


def carry_out(folder, pairs):
    """Through temporary names, so files can swap names. All or nothing."""
    done, tag = [], f".rename-{os.getpid()}-{time.time_ns()}-"
    steps = [(old, f"{tag}{i}") for i, (old, _) in enumerate(pairs)] \
        + [(f"{tag}{i}", new) for i, (_, new) in enumerate(pairs)]
    try:
        for old, new in steps:
            move(folder, old, new)
            done.append((old, new))
    except ToolError:
        for old, new in reversed(done):
            move(folder, new, old)
        raise


def act(name, id, form):
    if name == "undo":
        try:
            log = json.loads(LOG.read_text())
        except (OSError, ValueError):
            raise ToolError("There is nothing to undo") from None
        carry_out(Path(log["folder"]), [(new, old) for old, new in log["pairs"]])
        LOG.unlink()
        return f"{len(log['pairs'])} old names are back in {short(log['folder'])}"
    if name != "apply":
        raise ToolError("Unknown action")
    folder, result = plan(options())
    if shown["key"] != signature(options()) or shown["plan"] != result:
        raise ToolError("The folder changed since the preview. Look again, then rename.")
    if any(problem for *_, problem in result):
        raise ToolError("Fix the problems first")
    pairs = [(old, new) for old, new, _ in result if old != new]
    if not pairs:
        raise ToolError("Nothing would change")
    for old, _ in pairs:
        changeable(str(folder / old))
    carry_out(folder, pairs)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps({"folder": str(folder), "pairs": pairs}))
    return f"Renamed {len(pairs)}. Undo last brings the old names back."


def detail(id):
    return {"lines": []}
