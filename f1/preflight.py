"""Look at an existing Fivetran or dbt account before building in it, and say what to reuse or delete; say at
the start whether OpenF1 is open and whether this chat was opened in the tutorial folder.

Read-only: it never changes anything. Deleting is always the learner's click in the product itself.
"""
from __future__ import annotations

from pathlib import Path

from . import dbt_platform, fivetran, openf1
from .config import Config
from .state import State


def fivetran_account(cfg: Config, st: State) -> list[str]:
    api = fivetran.Api(cfg)
    groups, conns = fivetran.account_connections(api)
    account = fivetran.guard_account(api, cfg, conns)  # refuses accounts that look like a company account
    prefix = cfg.prefix.lower() + "_"
    ours = [c for c in conns if str(c.get("schema", "")).startswith(prefix)]
    others = [c for c in conns if c not in ours]
    lines = [f"Fivetran account: {account}; {len(groups)} destination(s), {len(conns)} connection(s)"]
    if any(g.get("name") == cfg.names.fivetran_group for g in groups):
        lines.append(f"found {cfg.names.fivetran_group} ({len(ours)} prefix-matched connection(s)). "
                     "Choose a new prefix for a separate copy, or explicitly choose --reuse-existing; "
                     "inspect the existing destination and connections first")
    if others:
        lines.append(f"{len(others)} other connection(s) stay as they are; nothing needs deleting. They share "
                     "this trial's 14 days and its free usage")
    else:
        lines.append("nothing else in this account: nothing to delete")
    return lines


def dbt_account(cfg: Config, st: State) -> list[str]:
    api = dbt_platform.Api(cfg, st)
    acct = api.account_id(st)
    base = f"/api/v3/accounts/{acct}"
    projects = api.call("GET", f"{base}/projects/", params={"limit": 100}) or []
    mine = [p for p in projects if p.get("name") == dbt_platform.project_name(cfg)]
    others = [p for p in projects if p not in mine]
    lines = [f"dbt account {acct}: {len(projects)} project(s)"]
    reused = dbt_platform.recorded(st, "dbt_project")
    if reused and reused.get("reused"):
        lines.append(f"already reusing {reused.get('name')} (the tutorial's environment and job are in it): "
                     "nothing to delete")
        return lines
    if mine:
        lines.append(f"found {mine[0]['name']}. Choose a new prefix for a separate copy or explicitly choose "
                     "--reuse-project after inspecting it")
        return lines
    if not others:
        lines.append("no projects yet: setup creates the tutorial's own project, nothing to delete")
        return lines
    lines.append("a dbt trial allows one active project, so the tutorial can't add its own. Suggestion:")
    for p in others:
        envs = api.call("GET", f"{base}/projects/{p['id']}/environments/", params={"limit": 100}) or []
        jobs = api.call("GET", f"/api/v2/accounts/{acct}/jobs/", params={"project_id": p["id"], "limit": 100}) or []
        used = bool(envs or jobs or p.get("repository_id"))
        what = f"{len(envs)} environment(s), {len(jobs)} job(s), " + \
            ("a git repository" if p.get("repository_id") else "no git repository")
        if used:
            lines.append(f"  {p.get('name')}: {what}. It's in use: REUSE it (bin/f1 dbt setup --reuse-project); "
                         "the tutorial works on its own branch and changes nothing else")
        else:
            lines.append(f"  {p.get('name')}: {what}. It looks empty (made by dbt's welcome screens): DELETE it "
                         "(Account settings > Projects > the project > Delete; the learner's click), then "
                         "bin/f1 dbt setup")
    lines.append("  or start a new dbt trial with another email")
    return lines


def openf1_status(cfg: Config, st: State) -> list[str]:
    """Is OpenF1's free API open right now? It locks during live F1 sessions, which would hit the learner in
    Lesson 2, so say so at the start and let them choose then."""
    why = openf1.probe()
    if not why:
        return ["OpenF1 is open: the live race data can be loaded in Lesson 2."]
    return [why,
            "Lessons 0 and 1 are not affected (Lesson 0 uses a saved copy). In Lesson 2 the learner can load four "
            "sample races from a saved copy now and the rest of the season later, or wait until the live session "
            "ends. Mention this now so it is no surprise."]


def chat_folder(cfg: Config, st: State, chat_dir: str) -> list[str]:
    """Was this chat opened in the tutorial folder? The analyst's tools (Lesson 4) load only there: the app reads a
    project's .mcp.json from the folder a chat starts in, and the installer makes the tutorial folder inside
    whichever folder the learner chose."""
    here = Path(chat_dir).expanduser().resolve()
    kit = cfg.kit_dir.resolve()
    if here == kit:
        return [f"This chat was opened in the tutorial folder ({kit}): the analyst's tools will load for Lesson 4."]
    return [f"This chat was opened in {here}, not in the tutorial folder ({kit}).",
            "Lessons 0 to 3 work from here, but Lesson 4 needs the analyst's tools, and they load only in a chat "
            "opened in the tutorial folder. Offer the learner the easy way now: open the tutorial folder itself as "
            "a project in a new chat (trust it if asked) and say Start the F1 tutorial; it resumes where they are. "
            "If they would rather carry on here, remind them before Lesson 4."]
