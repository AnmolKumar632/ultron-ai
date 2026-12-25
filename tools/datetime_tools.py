from __future__ import annotations

import datetime as dt


def get_current_datetime() -> dict[str, str]:
    now = dt.datetime.now().astimezone()
    return {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "day": now.strftime("%A"),
        "timezone": str(now.tzinfo),
        "year": str(now.year),
    }
