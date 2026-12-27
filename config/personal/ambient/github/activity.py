#!/usr/bin/env python3

import os
import sys
import json
import time
import tempfile
import subprocess

from datetime import date, timedelta
from pathlib import Path


os.umask(0o077)

STATE = Path.home() / ".local/state/personal/ambient"

CACHE = STATE / "github.json"

CACHE_TTL = 900

QUERY = """
query {
    viewer {
        login
        contributionsCollection {
            contributionCalendar {
                totalContributions
                weeks {
                    contributionDays {
                        date
                        contributionCount
                        contributionLevel
                        weekday
                    }
                }
            }
        }
    }
}
"""

LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4
}


def load_cache():
    try:
        return json.loads(
            CACHE.read_text()
        )

    except (
        OSError,
        ValueError
    ):
        return None


def save_cache(data):
    STATE.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=STATE,
            delete=False
        ) as file:
            temporary = Path(file.name)

            json.dump(
                data,
                file,
                separators=(",", ":")
            )

        os.replace(temporary, CACHE)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def fetch():
    result = subprocess.run(
        [
            "gh",
            "api",
            "graphql",
            "-f",
            f"query={QUERY}"
        ],
        capture_output=True,
        text=True,
        timeout=20,
        env={
            **os.environ,
            "GH_PROMPT_DISABLED": "1"
        }
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.strip()
            or "GitHub request failed"
        )

    response = json.loads(
        result.stdout
    )

    if response.get("errors"):
        raise RuntimeError(
            "GitHub GraphQL request failed"
        )

    viewer = response["data"]["viewer"]

    calendar = viewer[
        "contributionsCollection"
    ]["contributionCalendar"]

    weeks = []

    for week in calendar["weeks"]:
        days = []

        for day in week["contributionDays"]:
            days.append({
                "date": day["date"],
                "count": day["contributionCount"],
                "level": LEVELS.get(
                    day["contributionLevel"],
                    0
                ),
                "weekday": day["weekday"]
            })

        weeks.append(days)

    return {
        "login": viewer["login"],
        "total": calendar["totalContributions"],
        "weeks": weeks,
        "updated": int(time.time())
    }


def calculate_stats(data):
    days = {
        date.fromisoformat(day["date"]): day["count"]
        for week in data["weeks"]
        for day in week
    }

    today = date.today()

    current_day = today

    if days.get(current_day, 0) == 0:
        current_day -= timedelta(days=1)

    streak = 0

    while days.get(current_day, 0) > 0:
        streak += 1
        current_day -= timedelta(days=1)

    longest = 0
    running = 0
    previous = None

    for day, count in sorted(days.items()):
        if day > today:
            continue

        if count > 0:
            if (
                previous is not None
                and day == previous + timedelta(days=1)
            ):
                running += 1
            else:
                running = 1

            longest = max(
                longest,
                running
            )
        else:
            running = 0

        previous = day

    last_seven = sum(
        days.get(
            today - timedelta(days=i),
            0
        )
        for i in range(7)
    )

    active_days = sum(
        count > 0
        for day, count in days.items()
        if day <= today
    )

    return {
        "today": days.get(today, 0),
        "lastSeven": last_seven,
        "currentStreak": streak,
        "longestStreak": longest,
        "activeDays": active_days
    }


def get_activity(force=False):
    cached = load_cache()

    if cached is not None:
        age = max(
            0,
            time.time() - cached["updated"]
        )

        if age < CACHE_TTL and not force:
            return {
                **cached,
                **calculate_stats(cached),
                "stale": False,
                "source": "cache"
            }

    try:
        data = fetch()

        save_cache(data)

        return {
            **data,
            **calculate_stats(data),
            "stale": False,
            "source": "network"
        }

    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        subprocess.TimeoutExpired
    ) as error:

        if cached is not None:
            return {
                **cached,
                **calculate_stats(cached),
                "stale": True,
                "source": "cache",
                "error": str(error)
            }

        return {
            "error": str(error),
            "stale": True,
            "source": "unavailable"
        }


def main():
    result = get_activity(
        force="--refresh" in sys.argv
    )

    print(
        json.dumps(
            result,
            separators=(",", ":")
        )
    )

    if "weeks" not in result:
        sys.exit(1)


if __name__ == "__main__":
    main()