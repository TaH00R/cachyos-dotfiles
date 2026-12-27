#!/usr/bin/env python3

import os
import sys
import json
import time
import signal
import sqlite3

from pathlib import Path
from datetime import datetime, date, timedelta
from contextlib import closing


os.umask(0o077)

STATE = Path.home() / ".local/state/personal/ambient"

DATABASE = STATE / "sessions.sqlite3"

INTERVAL = 5

MAX_INTERVAL = 15

RUNNING = True

SIGNATURE = os.environ.get(
    "HYPRLAND_INSTANCE_SIGNATURE",
    "unknown"
)


def connect():
    STATE.mkdir(
        parents=True,
        exist_ok=True
    )

    db = sqlite3.connect(
        DATABASE,
        timeout=10
    )

    db.row_factory = sqlite3.Row

    db.execute("PRAGMA journal_mode=WAL")

    db.execute("PRAGMA busy_timeout=10000")

    db.executescript("""
        CREATE TABLE IF NOT EXISTS daily (
            day TEXT PRIMARY KEY,
            active REAL NOT NULL DEFAULT 0,
            idle REAL NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            started REAL NOT NULL,
            active REAL NOT NULL DEFAULT 0,
            idle REAL NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS tracker (
            id INTEGER PRIMARY KEY CHECK(id = 1),
            session_id TEXT NOT NULL,
            state TEXT NOT NULL,
            updated REAL NOT NULL,
            monotonic REAL NOT NULL,
            boottime REAL NOT NULL
        );
    """)

    db.commit()

    DATABASE.chmod(0o600)

    return db


def clocks():
    return (
        time.time(),
        time.monotonic(),
        time.clock_gettime(time.CLOCK_BOOTTIME)
    )


def initialize(db):
    wall, monotonic, boottime = clocks()

    db.execute("BEGIN IMMEDIATE")

    db.execute("""
        INSERT OR IGNORE INTO sessions (
            id,
            started
        )
        VALUES (?, ?)
    """, (
        SIGNATURE,
        wall
    ))

    db.execute("""
        INSERT INTO tracker (
            id,
            session_id,
            state,
            updated,
            monotonic,
            boottime
        )
        VALUES (1, ?, 'active', ?, ?, ?)

        ON CONFLICT(id) DO UPDATE SET
            session_id = excluded.session_id,
            state = 'active',
            updated = excluded.updated,
            monotonic = excluded.monotonic,
            boottime = excluded.boottime
    """, (
        SIGNATURE,
        wall,
        monotonic,
        boottime
    ))

    db.commit()


def add_daily(db, start, end, seconds, state):
    if state not in ("active", "idle"):
        return

    if seconds <= 0:
        return

    cursor = start

    remaining = seconds

    while cursor < end and remaining > 0:
        current = datetime.fromtimestamp(cursor)

        day = current.date()

        midnight = datetime.combine(
            day + timedelta(days=1),
            datetime.min.time()
        ).timestamp()

        boundary = min(
            end,
            midnight
        )

        portion = min(
            remaining,
            boundary - cursor
        )

        if portion <= 0:
            break

        db.execute(f"""
            INSERT INTO daily (
                day,
                {state}
            )
            VALUES (?, ?)

            ON CONFLICT(day) DO UPDATE SET
                {state} = {state} + excluded.{state}
        """, (
            day.isoformat(),
            portion
        ))

        remaining -= portion

        cursor = boundary


def update(db, next_state=None):
    db.execute("BEGIN IMMEDIATE")

    current = db.execute("""
        SELECT *
        FROM tracker
        WHERE id = 1
    """).fetchone()

    if current is None:
        db.rollback()
        return

    wall, monotonic, boottime = clocks()

    state = current["state"]

    elapsed = (
        monotonic - current["monotonic"]
    )

    sleep_gap = (
        boottime
        - current["boottime"]
        - elapsed
    )

    wall_elapsed = (
        wall - current["updated"]
    )

    valid = (
        0 < elapsed <= MAX_INTERVAL
        and sleep_gap < 1
        and abs(wall_elapsed - elapsed) < 2
    )

    if valid and state in ("active", "idle"):
        db.execute(f"""
            UPDATE sessions

            SET {state} = {state} + ?

            WHERE id = ?
        """, (
            elapsed,
            current["session_id"]
        ))

        add_daily(
            db,
            wall - elapsed,
            wall,
            elapsed,
            state
        )

    db.execute("""
        UPDATE tracker

        SET
            state = ?,
            updated = ?,
            monotonic = ?,
            boottime = ?

        WHERE id = 1
    """, (
        next_state or state,
        wall,
        monotonic,
        boottime
    ))

    db.commit()


def set_state(state):
    if state not in (
        "active",
        "idle",
        "sleep"
    ):
        raise ValueError(
            "Invalid tracker state"
        )

    with closing(connect()) as db:
        update(db, state)


def get_status():
    with closing(connect()) as db:
        tracker = db.execute("""
            SELECT *
            FROM tracker
            WHERE id = 1
        """).fetchone()

        session = db.execute("""
            SELECT *
            FROM sessions
            WHERE id = ?
        """, (
            SIGNATURE,
        )).fetchone()

        today = date.today()

        week = []

        for offset in range(6, -1, -1):
            day = today - timedelta(
                days=offset
            )

            usage = db.execute("""
                SELECT active, idle

                FROM daily

                WHERE day = ?
            """, (
                day.isoformat(),
            )).fetchone()

            week.append({
                "date": day.isoformat(),
                "label": day.strftime("%a"),
                "active": int(
                    usage["active"]
                ) if usage else 0,
                "idle": int(
                    usage["idle"]
                ) if usage else 0
            })

        active = (
            float(session["active"])
            if session else 0
        )

        idle = (
            float(session["idle"])
            if session else 0
        )

        state = (
            tracker["state"]
            if tracker else "offline"
        )

        fresh = (
            tracker is not None
            and tracker["session_id"] == SIGNATURE
            and time.time() - tracker["updated"]
            <= MAX_INTERVAL
        )

        if not fresh:
            state = "offline"

        return {
            "session": int(active + idle),
            "started": (
                session["started"]
                if session else None
            ),
            "active": int(active),
            "idle": int(idle),
            "today": week[-1]["active"],
            "weekly": sum(
                day["active"]
                for day in week
            ),
            "state": state,
            "week": week
        }


def stop_handler(signum, frame):
    global RUNNING

    RUNNING = False


def daemon():
    signal.signal(
        signal.SIGTERM,
        stop_handler
    )

    signal.signal(
        signal.SIGINT,
        stop_handler
    )

    with closing(connect()) as db:
        initialize(db)

        print(
            "Session tracker started",
            flush=True
        )

        while RUNNING:
            time.sleep(INTERVAL)

            update(db)

        update(db, "sleep")


def main():
    action = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "status"
    )

    if action == "daemon":
        daemon()

    elif action == "status":
        print(
            json.dumps(
                get_status(),
                separators=(",", ":")
            )
        )

    elif action in (
        "active",
        "idle",
        "sleep"
    ):
        set_state(action)

    else:
        raise ValueError(
            f"Unknown action: {action}"
        )


if __name__ == "__main__":
    try:
        main()

    except Exception as error:
        print(
            str(error),
            file=sys.stderr
        )

        sys.exit(1)