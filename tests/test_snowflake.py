import re
import shutil
from pathlib import Path

import pytest

from f1 import remove, snowflake as sf
from f1.errors import F1Error
from f1.state import State

KIT_SQL = Path(__file__).resolve().parent.parent / "sql"


@pytest.fixture
def kit_sql(cfg):
    shutil.copytree(KIT_SQL, cfg.kit_dir / "sql", ignore=shutil.ignore_patterns("ready"))
    return cfg


@pytest.fixture
def keys(tmp_path):
    return tmp_path / "keys"


def test_keys_are_private_and_made_once(cfg, keys):
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    paths = sf.key_paths(cfg, keys)
    assert (keys.stat().st_mode & 0o777) == 0o700
    for p in paths.values():
        assert (p.stat().st_mode & 0o777) == 0o600
    assert paths["svc"].read_text().startswith("-----BEGIN PRIVATE KEY-----")          # PKCS8
    assert paths["svc_pkcs1"].read_text().startswith("-----BEGIN RSA PRIVATE KEY-----")  # PKCS1 for dbt
    assert sf.public_key_body(paths["svc"]) != sf.public_key_body(paths["agent"])
    before = paths["svc"].read_bytes()
    lines = sf.make_keys(cfg, st, keys)                                                  # re-run keeps them
    assert paths["svc"].read_bytes() == before and all(l.startswith("kept") for l in lines)
    assert {i["id"] for i in st.installed if i["kind"] == "file"} == {str(p) for p in paths.values()}


def test_pkcs1_is_the_same_key(cfg, keys):
    sf.make_keys(cfg, State(cfg.state_path), keys)
    p = sf.key_paths(cfg, keys)
    assert sf.public_key_body(p["svc"]) == sf.public_key_body(p["svc_pkcs1"])


def test_setup_sql_has_public_keys_only_and_prefixed_names(kit_sql, keys):
    cfg = kit_sql
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    text = sf.render_setup(cfg, keys)
    assert "PRIVATE KEY" not in text and "{{" not in text
    assert sf.public_key_body(sf.key_paths(cfg, keys)["agent"]) in text
    created = re.findall(r"create (?:warehouse|database|role|user) if not exists (\w+)", text)
    assert created and all(name.startswith("F1T_") for name in created)
    assert {n for _, n in sf.objects(cfg)} == set(created)
    assert "warehouse_size = 'XSMALL' auto_suspend = 60" in text
    assert not re.search(r"\bF1_(DEMO|WH|SVC|AGENT|LOADER|TRANSFORMER|ANALYST)\b", text)   # never the live demo


def test_setup_records_objects_for_removal(kit_sql, keys):
    cfg = kit_sql
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    sf.write_setup(cfg, st, keys)
    sf.write_setup(cfg, st, keys)                                                        # re-run: no duplicates
    recorded = [(i["type"], i["id"]) for i in st.installed if i["kind"] == "snowflake"]
    assert recorded == sf.objects(cfg)


def test_teardown_drops_recorded_objects_users_last(kit_sql, keys):
    cfg = kit_sql
    items = [{"kind": "snowflake", "id": n, "type": t} for t, n in reversed(sf.objects(cfg))]
    text = sf.render_teardown(cfg, items)
    drops = re.findall(r"drop (\w+) if exists (\w+);", text)
    assert drops[0] == ("database", "F1T_DEMO") and drops[-1] == ("user", "F1T_SVC")
    assert len(drops) == 7


@pytest.mark.parametrize("item", [{"kind": "snowflake", "id": "F1_DEMO", "type": "database"},
                                  {"kind": "snowflake", "id": "F1T_DEMO", "type": "schema"},
                                  {"kind": "snowflake", "id": "OTHER_WH", "type": "warehouse"}])
def test_teardown_refuses_anything_else(kit_sql, item):
    with pytest.raises(F1Error):
        sf.render_teardown(kit_sql, [item])


@pytest.mark.parametrize("raw,want", [("abcdefg-xy12345", "ABCDEFG-XY12345"),
                                      ("https://abcdefg-xy12345.snowflakecomputing.com/", "ABCDEFG-XY12345"),
                                      ("ABCDEFG.MY_ACCOUNT", "ABCDEFG-MY_ACCOUNT")])
def test_account_identifier(raw, want):
    assert sf.normalise_account(raw) == want


@pytest.mark.parametrize("raw", ["", "xy12345", "abc def-1", "abc-12;drop"])
def test_bad_account_identifier(raw):
    with pytest.raises(F1Error):
        sf.normalise_account(raw)


def test_remove_waits_for_teardown(kit_sql, keys, monkeypatch, capsys):
    cfg = kit_sql
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    sf.write_setup(cfg, st, keys)
    monkeypatch.setattr(sf, "is_gone", lambda *a, **k: False)
    assert remove.run(cfg, st, "cloud", yes=True) == 1
    assert (cfg.kit_dir / "sql" / "ready" / "teardown_F1T.sql").exists()
    assert any(i["kind"] == "snowflake" for i in st.installed)                          # nothing forgotten yet
    monkeypatch.setattr(sf, "is_gone", lambda *a, **k: True)
    assert remove.run(cfg, st, "cloud", yes=True) == 0
    assert not any(i["kind"] == "snowflake" for i in State(cfg.state_path).installed)


def test_remove_snowflake_done_flag_skips_the_login_check(kit_sql, keys, monkeypatch):
    cfg = kit_sql
    st = State(cfg.state_path)
    sf.make_keys(cfg, st, keys)
    sf.write_setup(cfg, st, keys)

    def boom(*a, **k):
        raise AssertionError("should not sign in")
    monkeypatch.setattr(sf, "is_gone", boom)
    assert remove.run(cfg, st, "cloud", yes=True, snowflake_done=True) == 0
