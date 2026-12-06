"""Where the learner is: the six-stage map with "you are here", one-line lesson summaries, and what is still running
in the cloud. Kept apart from the lessons so `bin/f1 status`, `map` and `check` all say it the same way."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from .config import Config
from .state import State

TITLES = {0: "See where we're going", 1: "Snowflake, your warehouse", 2: "Fivetran loads the data",
          3: "dbt makes it trustworthy", 4: "Give an agent the keys", 5: "Teach it to read", 6: "Prove it"}

# The six stages in the order data flows (the lessons visit them in a different order).
# stage, tool, its part of the F1 team (the picture in AGENTS.md), lessons that build it
STAGES = [
    ("SOURCE", "OpenF1 API + FIA documents", "the timing feed and FIA papers, at the track", (0,)),
    ("LOAD", "Fivetran", "the data link back to the factory, by itself", (2,)),
    ("STORE", "Snowflake", "mission control at the factory, a pass each", (1,)),
    ("MODEL", "dbt", "race engineers: drivers, teams, points, notes", (3,)),
    ("SEARCH", "embeddings (Ollama)", "finding the right rule by topic, not words", (5,)),
    ("ANSWER", "MCP server → Claude, Codex", "pit-wall analysts with read-only passes", (4, 6)),
]

DONE = {
    0: "You've seen how raw the timing feed is: a car number, not a driver or a team. Next: mission control.",
    1: "Your warehouse is ready, and the AI's user can only read. Next: Fivetran fills it with F1 data.",
    2: "Real F1 data is in your warehouse and stays fresh by itself. Next: dbt gives it meaning.",
    3: "The data speaks in drivers, teams and positions, and the AI's briefing notes (the context layer) exist. "
       "Next: the AI uses them.",
    4: "You explored how context helps an AI use your data. Next: teach it to read documents.",
    5: "You explored document search and its sources. Next: try another AI.",
    6: "You've built the tutorial and explored how context supports answers.",
}


def embedding_update(cfg: Config, status: str, message: str) -> None:
    path = cfg.kit_dir / "logs" / "embed-progress.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"status": status, "message": message, "pid": os.getpid(),
                               "updated_at": datetime.now(timezone.utc).isoformat()}))
    os.replace(tmp, path)


def readiness(cfg: Config, st: State) -> list[str]:
    """Report observations separately from historical lesson completion."""
    out = []
    if any(i['kind'] == 'fivetran' and i.get('type') == 'connection' for i in st.installed):
        try:
            from . import fivetran
            out.extend(f"Fivetran {name}: {fivetran.describe_status(c)}" for name, c in fivetran.status(cfg, st))
        except Exception:
            out.append("Fivetran sync status: unavailable; check the Fivetran UI.")
    if any(i['kind'] == 'dbt' and i.get('type') == 'dbt_job' for i in st.installed):
        try:
            from . import dbt_platform
            run = dbt_platform.last_run(cfg, st)
            out.append(f"Latest dbt run: {run.get('status_humanized', 'unknown')}" if run else "Latest dbt run: not found.")
        except Exception:
            out.append("Latest dbt run: unavailable; check the dbt UI.")
    path = cfg.kit_dir / 'logs' / 'embed-progress.json'
    try:
        marker = json.loads(path.read_text())
        if marker.get('status') == 'running':
            try:
                os.kill(int(marker['pid']), 0)
                out.append(f"Document search update: {marker.get('message', 'running')}")
            except (ProcessLookupError, KeyError, ValueError):
                out.append("Document search update stopped or its process cannot be found; check coverage.")
            except PermissionError:
                out.append("Document search update status cannot be verified; check coverage.")
        else:
            out.append(f"Document search update: {marker.get('message', 'status unknown')}")
    except (OSError, ValueError, TypeError):
        out.append("Document search update status is unknown.")
    out.append("Search coverage and freshness after a data refresh are not automatically verified; run bin/f1 check 5.")
    return out


def map_text(lesson: int | None) -> str:
    lines = []
    for n, (stage, tool, picture, at) in enumerate(STAGES):
        mark = "▶" if lesson in at else " "
        here = "   ← you are here" if lesson in at else ""
        lines.append(f" {mark} {stage:7} {tool:28} {picture}{here}")
        if n < len(STAGES) - 1:
            lines.append("   │")
    return "\n".join(lines)


def next_lesson(st: State) -> int | None:
    return next((n for n in TITLES if not st.is_done(n)), None)


def running(cfg: Config, st: State) -> list[str]:
    """Best effort: cloud work still going on. Never raises; an unreachable service is just left out."""
    out = []
    if any(i["kind"] == "fivetran" and i.get("type") == "connection" for i in st.installed):
        try:
            from . import fivetran
            for name, c in fivetran.status(cfg, st):
                state = (c.get("status") or {}).get("sync_state")
                if c and not c.get("paused") and state == "syncing":
                    what = "the full season" if st.fact("fivetran_widened_at") else "its first data"
                    out.append(f"Fivetran is loading {what} into {name}")
        except Exception:
            pass
    if any(i["kind"] == "dbt" and i.get("type") == "dbt_job" for i in st.installed):
        try:
            from . import dbt_platform
            run = dbt_platform.last_run(cfg, st)
            if run and not run.get("is_complete"):
                out.append(f"the dbt job is running ({run.get('status_humanized', '')})")
        except Exception:
            pass
    return out
