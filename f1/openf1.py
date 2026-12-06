"""Lesson 0: ask the public OpenF1 API one question, live, and show how raw the answer is.

Who won the 2025 British Grand Prix, and what was the weather? Five small calls, 2.1 s apart (OpenF1's limit).
If OpenF1 is refusing requests (it does during live F1 sessions), use the saved copy and say so.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from .errors import F1Error

BASE = "https://api.openf1.org/v1/"
GAP_SECONDS = 2.1
SAMPLE = Path(__file__).resolve().parent.parent / "lessons" / "data" / "british-gp-2025.json"


class Refused(Exception):
    pass


def _get(path: str) -> list:
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "f1-tutorial"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise Refused("OpenF1 is refusing requests: a live F1 session is on (HTTP 401)") from None
        raise Refused(f"OpenF1 answered HTTP {e.code}") from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise Refused(f"could not reach OpenF1 ({getattr(e, 'reason', e)})") from None
    finally:
        time.sleep(GAP_SECONDS)
    if isinstance(data, dict):  # {"detail": "No results found."}
        return []
    return data


def probe() -> str | None:
    """Is OpenF1 serving requests right now? None if it is, otherwise one plain sentence saying why not.

    One small request, no pause: Lesson 2 asks this before it uploads the race connector, so a locked API
    (live F1 session) becomes a choice for the learner, not a failed sync.
    """
    req = urllib.request.Request(BASE + "meetings?year=2025&meeting_key=1277", headers={"User-Agent": "f1-tutorial"})
    try:
        with urllib.request.urlopen(req, timeout=30):
            return None
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return "OpenF1 is refusing requests: a live F1 session is on (HTTP 401)"
        return f"OpenF1 answered HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError) as e:
        return f"could not reach OpenF1 ({getattr(e, 'reason', e)})"


def fetch_live() -> dict:
    meetings = _get("meetings?year=2025&country_name=United%20Kingdom")
    if not meetings:
        raise Refused("OpenF1 returned no 2025 British GP")
    mk = meetings[0]["meeting_key"]
    sessions = _get(f"sessions?meeting_key={mk}&session_name=Race")
    sk = sessions[0]["session_key"]
    result = _get(f"session_result?session_key={sk}&position%3C=3")
    winner_no = next(r["driver_number"] for r in result if r["position"] == 1)
    drivers = _get(f"drivers?session_key={sk}&driver_number={winner_no}")
    weather = _get(f"weather?session_key={sk}")
    return {"meetings": meetings, "sessions": sessions, "session_result": result, "drivers": drivers,
            "weather": weather}


def summarise(raw: dict) -> dict:
    meeting, session = raw["meetings"][0], raw["sessions"][0]
    winner = next(r for r in raw["session_result"] if r["position"] == 1)
    driver = raw["drivers"][0]
    w = raw["weather"]
    rainy = sum(1 for x in w if x["rainfall"])
    return {
        "race": meeting["meeting_name"] + " " + str(meeting["year"]),
        "circuit": meeting["circuit_short_name"],
        "date": session["date_start"][:10],
        "winner_number": winner["driver_number"],
        "winner_name": f"{driver['first_name']} {driver['last_name']}",
        "team": driver["team_name"],
        "air_c": [min(x["air_temperature"] for x in w), max(x["air_temperature"] for x in w)],
        "track_c": [min(x["track_temperature"] for x in w), max(x["track_temperature"] for x in w)],
        "rain_readings": rainy,
        "weather_readings": len(w),
    }


def peek() -> tuple[dict, dict, str]:
    """Returns (raw, summary, source) where source is 'live' or 'saved copy'."""
    try:
        raw, source = fetch_live(), "live"
    except Refused as why:
        print(f"  ({why}; using the saved copy from 2026-12-05 instead)")
        try:
            raw = json.loads(SAMPLE.read_text())
        except FileNotFoundError:
            raise F1Error("OpenF1 is unavailable and the saved copy is missing; try again later") from None
        source = "saved copy"
    return raw, summarise(raw), source
