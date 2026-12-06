"""Save a copy of the OpenF1 data that the small connector configuration loads (four 2025 races).

The copy is a backup for when the OpenF1 API can't serve it (OpenF1 locks its free API during live F1 sessions).
It makes exactly the requests `connectors/openf1/connector.py` makes for `configuration.small.json`, and writes
each response unchanged as gzipped JSON under `connectors/openf1/snapshot/`, plus a `manifest.json`.

The data is OpenF1's, under CC BY-NC-SA 4.0: see `connectors/openf1/snapshot/README.md`. Non-commercial,
educational use only.

Run it from the repo root with the tutorial's own Python:

    .venv/bin/python dev/snapshot_openf1.py

It stops with a plain message if OpenF1 is locked (HTTP 401); run it again later.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CONNECTOR = ROOT / "connectors" / "openf1"
OUT = CONNECTOR / "snapshot"
API = "https://api.openf1.org/v1/"
DELAY = 2.1  # the same polite pace as the connector


class Locked(Exception):
    pass


class Client:
    def __init__(self):
        self.last = 0.0
        self.last_status = None
        self.http = requests.Session()
        self.http.headers["User-Agent"] = "f1-tutorial-snapshot (non-commercial, educational)"

    def get(self, endpoint: str, **params) -> list:
        for attempt in range(8):
            time.sleep(max(0.0, DELAY - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            try:
                r = self.http.get(API + endpoint, params=params, timeout=180)
            except (requests.Timeout, requests.ConnectionError):
                time.sleep(min(120, 2**attempt))
                continue
            if r.status_code == 401:
                raise Locked(
                    "OpenF1 answered 401: its free API is locked during a live F1 session. Try again later."
                )
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(max(float(r.headers.get("Retry-After", 0)), min(120, 2**attempt)))
                continue
            if r.status_code == 404:  # no data for this session: the connector records it as empty too
                self.last_status = 404
                return []
            self.last_status = r.status_code
            r.raise_for_status()
            rows = r.json()
            if not isinstance(rows, list):
                raise ValueError(f"expected a list from {endpoint}")
            return rows
        raise RuntimeError(f"OpenF1 retries exhausted: {endpoint} {params}")


def write(rel: str, rows: list) -> dict:
    """Write rows as gzipped JSON (fixed mtime, so the same data gives the same bytes)."""
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)  # one flat folder: see snapshot_file() in the connector
    raw = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    with path.open("wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
        gz.write(raw)
    return {"file": rel, "rows": len(rows), "sha256": hashlib.sha256(raw).hexdigest()}


def qualifying_for(sessions: list, race: dict) -> dict:
    found = [
        s for s in sessions
        if s["meeting_key"] == race["meeting_key"] and s["session_name"] == "Qualifying"
        and not s.get("is_cancelled")
    ]
    if len(found) != 1:
        raise ValueError(f"expected one qualifying session for meeting {race['meeting_key']}")
    return found[0]


def main() -> int:
    config = json.loads((CONNECTOR / "configuration.small.json").read_text())
    years = sorted({int(y) for y in config["years"].split(",")})
    meeting_keys = {int(k) for k in config["meeting_keys"].split(",")}
    endpoints = config["endpoints"].split(",")
    client = Client()
    requests_made = []

    try:
        sessions = []
        for year in years:
            meetings = client.get("meetings", year=year)
            year_sessions = client.get("sessions", year=year)
            requests_made.append({"endpoint": "meetings", "params": {"year": year},
                                  **write(f"meetings-{year}.json.gz", meetings)})
            requests_made.append({"endpoint": "sessions", "params": {"year": year},
                                  **write(f"sessions-{year}.json.gz", year_sessions)})
            sessions.extend(year_sessions)

        cutoff = datetime.now(timezone.utc) - timedelta(minutes=30)
        races = sorted(
            (s for s in sessions
             if s["session_name"] == "Race" and not s.get("is_cancelled") and s.get("date_end")
             and datetime.fromisoformat(s["date_end"].replace("Z", "+00:00")) <= cutoff
             and s["meeting_key"] in meeting_keys),
            key=lambda s: s["date_start"],
        )
        if {r["meeting_key"] for r in races} != meeting_keys:
            raise ValueError(f"found races for meetings {sorted(r['meeting_key'] for r in races)}, "
                             f"expected {sorted(meeting_keys)}")

        for race in races:
            for endpoint in endpoints:
                key = qualifying_for(sessions, race)["session_key"] if endpoint == "starting_grid" \
                    else race["session_key"]
                rows = client.get(endpoint, session_key=key)
                entry = write(f"{endpoint}-{key}.json.gz", rows)
                requests_made.append({"endpoint": endpoint, "params": {"session_key": key},
                                      "http_status": client.last_status, **entry})
                print(f"  {endpoint} {key}: {entry['rows']} rows", flush=True)
    except Locked as e:
        print(e, file=sys.stderr)
        return 2

    manifest = {
        "source": "OpenF1 API (https://openf1.org), https://api.openf1.org/v1/",
        "licence": "CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/); see README.md",
        "use": "Non-commercial, educational use only.",
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "configuration": "connectors/openf1/configuration.small.json",
        "races": [{"meeting_key": r["meeting_key"], "session_key": r["session_key"],
                   "location": r.get("location"), "date_start": r["date_start"]} for r in races],
        "requests": requests_made,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    total = sum(f.stat().st_size for f in OUT.rglob("*.gz"))
    print(f"saved {len(requests_made)} responses ({total / 1e6:.1f} MB gzipped) in {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
