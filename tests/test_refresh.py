import pytest

from f1 import dbt_platform, fivetran, refresh
from f1.errors import F1Error
from f1.state import State


def test_refresh_waits_for_both_completed_feeds_before_dbt(cfg, monkeypatch):
    st = State(cfg.state_path)
    for ident, name in (("one", "f1t_openf1"), ("two", "f1t_documents")):
        st.record("fivetran", f"connection:{ident}", existed=False, type="connection", name=name)
    calls = []
    syncing = [("f1t_openf1", {"succeeded_at": "2026-12-06T16:00:00Z",
                                 "status": {"sync_state": "syncing"}}),
               ("f1t_documents", {"succeeded_at": "2026-12-06T16:00:00Z",
                                  "status": {"sync_state": "scheduled"}})]
    ready = [(name, {**item, "status": {"sync_state": "scheduled"}}) for name, item in syncing]
    snapshots = iter((syncing, ready))
    monkeypatch.setattr(fivetran, "status", lambda *args: calls.append("source") or next(snapshots))
    monkeypatch.setattr(refresh.time, "sleep", lambda seconds: calls.append("wait"))
    monkeypatch.setattr(dbt_platform, "trigger", lambda *args: calls.append("build") or "started")
    monkeypatch.setattr(dbt_platform, "wait", lambda *args: {"id": 7, "is_complete": True,
                                                              "status_humanized": "Success"})
    monkeypatch.setattr(dbt_platform, "empty_run_reason", lambda *args: None)
    assert refresh.build(cfg, st, 1, 1, progress=lambda line: None)["id"] == 7
    assert calls == ["source", "wait", "source", "build"]


def test_refresh_does_not_embed_after_failed_dbt(cfg, monkeypatch):
    st = State(cfg.state_path)
    for ident in ("one", "two"):
        st.record("fivetran", f"connection:{ident}", existed=False, type="connection")
    monkeypatch.setattr(fivetran, "status", lambda *args: [(name, {"succeeded_at": "2026-12-06T16:00:00Z",
                            "status": {"sync_state": "scheduled"}}) for name in ("openf1", "documents")])
    monkeypatch.setattr(dbt_platform, "trigger", lambda *args: "started")
    monkeypatch.setattr(dbt_platform, "wait", lambda *args: {"is_complete": True, "status_humanized": "Error"})
    with pytest.raises(F1Error, match="did not succeed"):
        refresh.build(cfg, st, 0, 1, progress=lambda line: None)


def test_refresh_rejects_old_success_after_widening(cfg, monkeypatch):
    st = State(cfg.state_path)
    st.set_fact("fivetran_widened_at", "2026-12-06T16:10:00Z")
    for ident in ("one", "two"):
        st.record("fivetran", f"connection:{ident}", existed=False, type="connection")
    monkeypatch.setattr(fivetran, "status", lambda *args: [(name, {"succeeded_at": "2026-12-06T16:00:00Z",
                            "status": {"sync_state": "scheduled"}}) for name in ("openf1", "documents")])
    started = []
    monkeypatch.setattr(dbt_platform, "trigger", lambda *args: started.append(True))
    with pytest.raises(F1Error, match="latest configuration"):
        refresh.build(cfg, st, 0, 1, progress=lambda line: None)
    assert not started
