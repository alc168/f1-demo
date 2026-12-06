"""Look at an existing Fivetran or dbt account before building in it, and say what to reuse or delete.

Read-only: it never changes anything. Deleting is always the learner's click in the product itself.
"""
from __future__ import annotations

from . import dbt_platform, fivetran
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
