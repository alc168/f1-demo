"""Guardrails added after a learner's run: lost keys, a secret pasted wrongly, and things to say at the start."""
import argparse

import pytest

from f1 import cli, dbt_platform, fivetran, openf1, preflight, secrets, snowflake as sf
from f1.errors import F1Error
from f1.state import State


@pytest.fixture
def keys(tmp_path):
    return tmp_path / "keys"


# secrets ---------------------------------------------------------------------------------------------------------

def test_a_short_code_is_not_a_dbt_token():
    why = secrets.problem("dbt_token", "047013")
    assert why and "6 characters" in why and "dbtu_" in why and "047013" not in why


def test_a_real_looking_token_is_accepted():
    assert secrets.problem("dbt_token", "dbtu_" + "a1B2c3D4" * 6) is None


def test_service_tokens_and_spaces_are_refused():
    assert "service token" in secrets.problem("dbt_token", "dbtc_" + "x" * 40)
    assert "space" in secrets.problem("dbt_token", "dbtu_aaaa bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb")


def test_fivetran_values_have_a_minimum_and_selftest_is_exempt():
    assert secrets.problem("fivetran_api_key", "abc")
    assert secrets.problem("fivetran_api_secret", "x" * 32) is None
    assert secrets.problem("selftest", "x") is None


def test_secret_check_command_refuses_without_printing_the_value(cfg, monkeypatch, capsys):
    import io
    monkeypatch.setattr("sys.stdin", io.StringIO("047013\n"))
    with pytest.raises(F1Error, match="nothing saved: it is only 6 characters") as e:
        cli.cmd_secret_check(cfg, State(cfg.state_path), argparse.Namespace(name="dbt_token"))
    assert "047013" not in str(e.value)
    monkeypatch.setattr("sys.stdin", io.StringIO("dbtu_" + "z" * 50 + "\n"))
    assert cli.cmd_secret_check(cfg, State(cfg.state_path), argparse.Namespace(name="dbt_token")) == 0


def test_the_dialog_script_checks_before_it_stores():
    script = (__import__("pathlib").Path(__file__).resolve().parent.parent / "bin" / "f1-secret").read_text()
    assert script.index("_secret-check") < script.index("add-generic-password")


# keys ------------------------------------------------------------------------------------------------------------

def test_lost_keys_are_noticed_only_if_the_tutorial_made_them(cfg, keys):
    st = State(cfg.state_path)
    assert sf.keys_lost(cfg, st, keys) == []                      # never made: not "lost"
    sf.make_keys(cfg, st, keys)
    assert sf.keys_lost(cfg, st, keys) == []
    sf.key_paths(cfg, keys)["svc"].unlink()
    assert [p.name for p in sf.keys_lost(cfg, st, keys)] == ["f1t_svc.p8"]


def test_the_missing_key_error_does_not_send_the_learner_to_keys_alone(cfg, keys):
    with pytest.raises(F1Error, match="rotate-keys") as e:
        sf.public_key_body(sf.key_paths(cfg, keys)["svc"])
    assert "would break the Snowflake logins" in str(e.value)


def test_rotate_makes_new_keys_when_the_old_ones_are_gone(cfg, keys):
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    old = sf.public_key_body(sf.key_paths(cfg, keys)["agent"])
    for p in sf.key_paths(cfg, keys).values():
        p.unlink()
    lines = sf.rotate_keys(cfg, st, keys_dir=keys)
    assert all(l.startswith("created") for l in lines) and sf.keys_lost(cfg, st, keys) == []
    assert sf.public_key_body(sf.key_paths(cfg, keys)["agent"]) != old


def test_rotate_refuses_to_touch_existing_keys_unless_told(cfg, keys):
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    before = sf.key_paths(cfg, keys)["svc"].read_bytes()
    with pytest.raises(F1Error, match="--replace"):
        sf.rotate_keys(cfg, st, keys_dir=keys)
    assert sf.key_paths(cfg, keys)["svc"].read_bytes() == before


def test_rotate_replace_keeps_the_old_keys_and_records_them(cfg, keys):
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    before = sf.key_paths(cfg, keys)["svc"].read_bytes()
    sf.rotate_keys(cfg, st, replace=True, keys_dir=keys)
    kept = list(keys.glob("f1t_svc.p8.replaced-*"))
    assert len(kept) == 1 and kept[0].read_bytes() == before and (kept[0].stat().st_mode & 0o777) == 0o600
    assert sf.key_paths(cfg, keys)["svc"].read_bytes() != before
    recorded = {i["id"] for i in st.installed if i["kind"] == "file"}
    assert str(kept[0]) in recorded and str(sf.key_paths(cfg, keys)["svc"]) in recorded


def test_push_keys_needs_approval_and_proof_the_logins_work(cfg, monkeypatch):
    st = State(cfg.state_path)
    with pytest.raises(F1Error, match="--share-service-key"):
        cli.cmd_sf_push_keys(cfg, st, argparse.Namespace(share_service_key=False))
    sent = []
    monkeypatch.setattr(sf, "connect", lambda *a, **k: (_ for _ in ()).throw(F1Error("Snowflake didn't accept the key")))
    monkeypatch.setattr(fivetran, "update_destination_key", lambda *a: sent.append("fivetran") or [])
    with pytest.raises(F1Error, match="didn't accept"):
        cli.cmd_sf_push_keys(cfg, st, argparse.Namespace(share_service_key=True))
    assert sent == []                          # nothing reached Fivetran: the new setup SQL hadn't run


def test_push_keys_updates_fivetran_and_dbt_once_the_logins_work(cfg, monkeypatch, capsys):
    st = State(cfg.state_path)
    st.record("fivetran", "destination:g1", existed=False, type="destination", name="F1T_DEMO")
    st.record("dbt", "project:9", existed=False, type="dbt_project", name="F1T F1 analyst")

    class Con:
        def close(self): pass
    monkeypatch.setattr(sf, "connect", lambda *a, **k: Con())
    monkeypatch.setattr(fivetran, "update_destination_key", lambda c, s: ["Fivetran destination now uses it", "  setup test X: PASSED"])
    monkeypatch.setattr(dbt_platform, "update_service_key", lambda c, s: ["dbt: 2 credential(s) updated"])
    assert cli.cmd_sf_push_keys(cfg, st, argparse.Namespace(share_service_key=True)) == 0
    out = capsys.readouterr().out
    assert "Fivetran destination now uses it" in out and "dbt: 2 credential(s) updated" in out


def test_fivetran_destination_update_sends_only_the_key_and_checks_the_result(cfg, keys, monkeypatch):
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    monkeypatch.setattr(sf, "key_paths", lambda c, d=None: {
        "svc": keys / "f1t_svc.p8", "svc_pkcs1": keys / "f1t_svc_pkcs1.pem", "agent": keys / "f1t_agent.p8"})
    st.record("fivetran", "group:g1", existed=False, type="group", name="F1T_DEMO")
    calls = []

    class Api:
        def __init__(self, cfg): pass
        def call(self, method, path, **kw):
            calls.append((method, path, kw["json"]))
            return {"setup_status": "connected", "setup_tests": [{"title": "Host Connection", "status": "PASSED"}]}
    monkeypatch.setattr(fivetran, "Api", Api)
    lines = fivetran.update_destination_key(cfg, st)
    method, path, body = calls[0]
    assert (method, path) == ("PATCH", "/destinations/g1")
    assert set(body["config"]) == {"auth", "private_key", "is_private_key_encrypted"}
    assert body["config"]["private_key"].startswith("-----BEGIN PRIVATE KEY-----")
    assert "connected" in lines[0]

    class Failing(Api):
        def call(self, *a, **k):
            return {"setup_status": "broken", "setup_tests": []}
    monkeypatch.setattr(fivetran, "Api", Failing)
    with pytest.raises(F1Error, match="isn't connected"):
        fivetran.update_destination_key(cfg, st)


def test_dbt_update_touches_only_the_service_users_keypair_credentials(cfg, keys, monkeypatch):
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    monkeypatch.setattr(sf, "key_paths", lambda c, d=None: {
        "svc": keys / "f1t_svc.p8", "svc_pkcs1": keys / "f1t_svc_pkcs1.pem", "agent": keys / "f1t_agent.p8"})
    st.record("dbt", "project:9", existed=False, type="dbt_project", name="F1T F1 analyst")
    st.set_fact("dbt_account_id", 5)
    posts = []

    class Api:
        def __init__(self, cfg, st): pass
        def account_id(self, st): return 5
        def call(self, method, path, **kw):
            if method == "GET":
                return [{"id": 1, "type": "snowflake", "auth_type": "keypair", "user": "F1T_SVC", "schema": "F1",
                         "target_name": "prod"},
                        {"id": 2, "type": "snowflake", "auth_type": "keypair", "user": "F1T_SVC", "schema": "F1_DEV",
                         "target_name": "dev"},
                        {"id": 3, "type": "snowflake", "auth_type": "password", "user": "SOMEONE"},
                        {"id": 4, "type": "snowflake", "auth_type": "keypair", "user": "SOMEONE_ELSE"}]
            posts.append((path, kw["json"]["schema"], kw["json"]["target_name"]))
    monkeypatch.setattr(dbt_platform, "Api", Api)
    lines = dbt_platform.update_service_key(cfg, st)
    assert [(p.rsplit("/", 2)[-2], s, t) for p, s, t in posts] == [("1", "F1", "prod"), ("2", "F1_DEV", "dev")]
    assert "2 credential" in lines[0]


# at the start ----------------------------------------------------------------------------------------------------

def test_preflight_says_when_openf1_is_locked(cfg, monkeypatch):
    st = State(cfg.state_path)
    monkeypatch.setattr(openf1, "probe", lambda: None)
    assert "open" in preflight.openf1_status(cfg, st)[0]
    monkeypatch.setattr(openf1, "probe", lambda: "OpenF1 is refusing requests: a live F1 session is on (HTTP 401)")
    lines = preflight.openf1_status(cfg, st)
    assert "401" in lines[0] and "four sample races" in lines[1]


def test_preflight_chat_folder(cfg, tmp_path):
    st = State(cfg.state_path)
    assert "opened in the tutorial folder" in preflight.chat_folder(cfg, st, str(cfg.kit_dir))[0]
    lines = preflight.chat_folder(cfg, st, str(tmp_path))
    assert "not in the tutorial folder" in lines[0] and "Start the F1 tutorial" in lines[1]
    assert "not in the tutorial folder" in preflight.chat_folder(cfg, st, str(cfg.kit_dir / "analyst"))[0]


def test_status_warns_about_lost_keys(cfg, keys, monkeypatch, capsys):
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    monkeypatch.setattr(sf, "KEYS_DIR", keys)
    monkeypatch.setattr(sf, "key_paths", lambda c, d=None: {
        "svc": keys / "f1t_svc.p8", "svc_pkcs1": keys / "f1t_svc_pkcs1.pem", "agent": keys / "f1t_agent.p8"})
    sf.key_paths(cfg)["svc"].unlink()
    cli.cmd_status(cfg, st, argparse.Namespace(quick=True))
    out = capsys.readouterr().out
    assert "key files made earlier are missing" in out and "rotate-keys" in out
