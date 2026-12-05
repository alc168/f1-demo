"""Lesson 3, Snowflake side: what dbt built, read as the read-only agent would read it."""
from __future__ import annotations

from . import snowflake as sf
from .config import Config
from .state import State

AGENT_TABLES = ("ROOT", "DBT_TABLES", "DBT_COLUMNS", "DBT_JOINS")
MINIMUM = {"ROOT": 1, "DBT_TABLES": 25, "DBT_COLUMNS": 150, "DBT_JOINS": 30}


def _agent(cfg: Config, st: State):
    return sf.connect(cfg, st, "agent")


def context_counts(cfg: Config, st: State) -> dict[str, int]:
    db = cfg.names.database
    con = _agent(cfg, st)
    try:
        sql = " union all ".join(f"select '{t}' as t, count(*) as n from {db}.AGENTS.{t}" for t in AGENT_TABLES)
        return {r["T"]: int(r["N"]) for r in sf.query(con, sql)}
    finally:
        con.close()


def context_sample(cfg: Config, st: State, join: str = "qualifying_to_race") -> dict:
    """The first lines of ROOT, and one join from the context, exactly as the agent reads them."""
    db = cfg.names.database
    con = _agent(cfg, st)
    try:
        root = sf.query(con, f"select content from {db}.AGENTS.ROOT limit 1")
        rows = sf.query(con, f"select join_name, from_table, to_table, join_type, sql_expression, description "
                             f"from {db}.AGENTS.DBT_JOINS where join_name = '{join}'")
        return {"root": root[0]["CONTENT"] if root else "", "join": rows[0] if rows else {}}
    finally:
        con.close()


def named_winner(cfg: Config, st: State, race: str = "Singapore") -> dict | None:
    """The same question as Lesson 2's raw query, now from dbt's tables: the answer has a name."""
    db = cfg.names.database
    con = _agent(cfg, st)
    try:
        from snowflake.connector import DictCursor
        with con.cursor(DictCursor) as cur:
            cur.execute(f"""
                select m.meeting_name, r.driver_number, d.full_name, e.driver_id
                from {db}.F1.session_result r
                join {db}.F1.sessions s on s.session_key = r.session_key
                join {db}.F1.meetings m on m.meeting_key = s.meeting_key
                join {db}.F1.session_entries e on e.session_key = r.session_key and e.driver_number = r.driver_number
                join {db}.F1.drivers d on d.driver_id = e.driver_id
                where m.meeting_name ilike %s and m.year = 2025 and s.session_name = 'Race' and r.position = 1""",
                        (f"%{race}%",))
            rows = cur.fetchall()
        return rows[0] if rows else None
    finally:
        con.close()
