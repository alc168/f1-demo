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
    try:
        previous = json.loads(path.read_text())
    except (OSError, ValueError):
        previous = {}
    stamp = datetime.now(timezone.utc).isoformat()
    marker = {"status": status, "message": message, "pid": os.getpid(), "updated_at": stamp,
              "completed_at": previous.get("completed_at"), "verified_at": previous.get("verified_at")}
    if status == "finished":
        marker.update(completed_at=stamp, verified_at=None)
    elif status == "verified":
        marker.update(completed_at=previous.get("completed_at") or previous.get("updated_at") or stamp,
                      verified_at=stamp)
    elif status == "running":
        marker["verified_at"] = None
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(marker))
    os.replace(tmp, path)


def _time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
    except ValueError:
        return None


def build_summary(st: State) -> str:
    """Configured components, separate from lesson checks and live health."""
    items = st.installed
    parts = []
    if any(i["kind"] == "snowflake" and i.get("type") == "database" for i in items):
        parts.append("Snowflake")
    if sum(i["kind"] == "fivetran" and i.get("type") == "connection" for i in items) >= 2:
        parts.append("Fivetran")
    if any(i["kind"] == "dbt" and i.get("type") == "dbt_job" for i in items):
        parts.append("dbt")
    if any(i["kind"] == "mcp" for i in items):
        parts.append("analyst tools")
    return "Build configured: " + (", ".join(parts) if parts else "not yet") + "."


def freshness_lines(connections: list[dict], run: dict | None, marker: dict) -> list[str]:
    """Compare completed stages; a successful historical check is not proof of current freshness."""
    raw = max((_time(c.get("succeeded_at")) for c in connections if _time(c.get("succeeded_at"))), default=None)
    model = _time((run or {}).get("finished_at")) if (run or {}).get("status_humanized") == "Success" else None
    embedded = _time(marker.get("completed_at") or
                     (marker.get("updated_at") if marker.get("status") in ("finished", "verified") else None))
    verified = _time(marker.get("verified_at")) if marker.get("status") == "verified" else None
    lines = []
    if raw and model:
        lines.append("The latest dbt run followed the latest completed Fivetran sync." if model >= raw else
                     "Models are older than the latest Fivetran sync; run bin/f1 refresh.")
    elif raw:
        lines.append("Model freshness is unverified; check the latest dbt run.")
    if model and embedded and embedded < model:
        lines.append("Document search is older than the latest dbt build; run bin/f1 embed, then bin/f1 check 5.")
    elif raw and model and raw > model and verified:
        lines.append("Document search reflects older modeled data until bin/f1 refresh completes.")
    elif verified and embedded and verified >= embedded and (not raw or (model and model >= raw)):
        lines.append(f"Document search coverage verified at {verified.strftime('%Y-%m-%d %H:%M UTC')}.")
    elif marker.get("status") == "finished":
        lines.append("Document search update finished; run bin/f1 check 5 to verify coverage.")
    elif not verified:
        lines.append("Document search coverage is unverified; run bin/f1 check 5.")
    return lines


def readiness(cfg: Config, st: State) -> list[str]:
    """Report observations separately from historical lesson completion."""
    out, connections, run = [], [], None
    if any(i['kind'] == 'fivetran' and i.get('type') == 'connection' for i in st.installed):
        try:
            from . import fivetran
            statuses = fivetran.status(cfg, st)
            connections = [c for _, c in statuses]
            out.extend(f"Fivetran {name}: {fivetran.describe_status(c)}" for name, c in statuses)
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
    marker = {}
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
    out.extend(freshness_lines(connections, run, marker))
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
