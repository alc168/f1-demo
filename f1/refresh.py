"""Refresh the model and document search after the two raw Fivetran feeds finish."""
from __future__ import annotations

import time
from datetime import datetime, timezone

from . import dbt_platform, fivetran
from .config import Config
from .errors import F1Error
from .state import State


def _timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
    except ValueError:
        return None


def wait_for_sources(cfg: Config, st: State, minutes: float, progress=print) -> None:
    """Do not build from a partly loaded feed. Report changes instead of printing the same line every poll."""
    if len(fivetran.recorded(st, "connection")) < 2:
        raise F1Error("both Fivetran connections must be set up before refresh")
    widened = _timestamp(st.fact("fivetran_widened_at"))
    deadline, last = time.monotonic() + minutes * 60, None
    while True:
        statuses = fivetran.status(cfg, st)
        if len(statuses) < 2 or any(not c for _, c in statuses):
            raise F1Error("a Fivetran connection is missing; run bin/f1 fivetran status")
        for name, c in statuses:
            if c.get("failed_at") and c["failed_at"] > (c.get("succeeded_at") or ""):
                raise F1Error(f"{name} failed after its last success; inspect its Fivetran status page")
        summary = ", ".join(f"{name}: {(c.get('status') or {}).get('sync_state', '?')}" for name, c in statuses)
        if summary != last:
            progress(summary)
            last = summary
        if all((success := _timestamp(c.get("succeeded_at"))) and (not widened or success >= widened)
               and (c.get("status") or {}).get("sync_state") != "syncing" for _, c in statuses):
            return
        if time.monotonic() >= deadline:
            raise F1Error("the Fivetran feeds have not completed the latest configuration; "
                          "run bin/f1 fivetran status, then bin/f1 refresh again later")
        time.sleep(min(30, max(0, deadline - time.monotonic())))


def build(cfg: Config, st: State, wait_sync: float, wait_dbt: float, progress=print) -> dict:
    wait_for_sources(cfg, st, wait_sync, progress)
    progress(dbt_platform.trigger(cfg, st))
    run = dbt_platform.wait(cfg, st, wait_dbt, progress)
    if not run or not run.get("is_complete") or run.get("status_humanized") != "Success":
        raise F1Error(f"dbt build did not succeed ({(run or {}).get('status_humanized', 'no run')}); "
                      "inspect the dbt job before embedding")
    reason = dbt_platform.empty_run_reason(cfg, st, run.get("id"))
    if reason:
        raise F1Error(reason)
    return run
