"""Where the learner is: the six-stage map with "you are here", one-line lesson summaries, and what is still running
in the cloud. Kept apart from the lessons so `bin/f1 status`, `map` and `check` all say it the same way."""
from __future__ import annotations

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
    4: "An AI answers from your data, and you measured what the context saves. Next: teach it to read documents.",
    5: "The AI can quote rules and interviews, with sources. Next: prove another AI gets the same answers.",
    6: "You've built it, proved it and can explain it. Well done.",
}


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
