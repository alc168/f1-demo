import json

import pytest

from f1.errors import F1Error
from f1.state import State


def test_record_is_idempotent_and_keeps_existed(tmp_path):
    st = State(tmp_path / "state.json")
    st.record("dir", "/x", existed=True)
    st.record("dir", "/x", existed=False, note="rerun")
    assert len(st.installed) == 1
    assert st.installed[0]["existed"] is True and st.installed[0]["note"] == "rerun"


def test_save_and_reload(tmp_path):
    p = tmp_path / "state.json"
    st = State(p)
    st.record("keychain", "dbt_token", existed=False)
    st.mark_done(0)
    st.set_answer(0, "q1", "raw data has car numbers, not names")
    st.set_fact("openf1_peek", {"winner_name": "Lando Norris"})
    st.save()
    again = State(p)
    assert again.is_done(0) and not again.is_done(1)
    assert again.find("keychain", "dbt_token")
    assert again.data["answers"]["0"]["q1"].startswith("raw")
    assert again.fact("openf1_peek")["winner_name"] == "Lando Norris"
    assert not list(tmp_path.glob(".state-*"))  # no temp files left behind


def test_damaged_file_is_reported_not_overwritten(tmp_path):
    p = tmp_path / "state.json"
    p.write_text("{not json")
    with pytest.raises(F1Error, match="damaged"):
        State(p)
    assert p.read_text() == "{not json"


def test_unknown_kind_rejected(tmp_path):
    with pytest.raises(ValueError):
        State(tmp_path / "s.json").record("s3_bucket", "x", existed=False)


def test_forget(tmp_path):
    st = State(tmp_path / "s.json")
    st.record("file", "/a", existed=False)
    st.forget("file", "/a")
    assert st.installed == []
    json.dumps(st.data)


def test_restart_learning_clears_progress_but_keeps_resources(tmp_path):
    st = State(tmp_path / "state.json")
    st.data["mode"] = "autonomous"
    st.data["track"] = "express"
    st.mark_done(0)
    st.set_answer(0, "q1", "data is in different places")
    st.set_fact("introduced", True)
    st.set_fact("openf1_peek", {"winner_name": "Lando Norris"})
    st.set_fact("autonomous_consent", {"at": "now"})
    st.set_fact("snowflake_account", "account")
    st.record("snowflake", "F1T_DEMO", existed=False)

    st.restart_learning()
    st.save()
    again = State(st.path)
    assert again.data["mode"] is None and again.data["track"] is None
    assert again.data["lessons"] == {} and again.data["answers"] == {}
    assert all(again.fact(key) is None for key in ("introduced", "openf1_peek", "autonomous_consent"))
    assert again.fact("snowflake_account") == "account"
    assert again.find("snowflake", "F1T_DEMO")
