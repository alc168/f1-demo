import subprocess
from pathlib import Path

import pytest

from f1 import remove
from f1.errors import F1Error
from f1.state import State


def make_state(cfg):
    st = State(cfg.state_path)
    st.record("kit_dir", str(cfg.kit_dir), existed=False)
    st.record("dir", str(cfg.kit_dir / ".tools"), existed=False)
    st.record("dir", str(cfg.kit_dir / ".venv"), existed=True)       # was already there: must survive
    st.record("snowflake", "F1T_DEMO", existed=False)
    st.record("keychain", "dbt_token", existed=False)
    return st


def test_plan_order_cloud_first_newest_first_folder_last(cfg):
    st = make_state(cfg)
    ids = [(i["kind"], i["id"]) for i in remove.plan(st, "all")]
    assert ids[0] == ("snowflake", "F1T_DEMO")
    assert ids[-1][0] == "kit_dir"
    assert ("dir", str(cfg.kit_dir / ".venv")) not in ids           # existed before: never removed
    assert ids.index(("keychain", "dbt_token")) < ids.index(("dir", str(cfg.kit_dir / ".tools")))


def test_local_refuses_while_cloud_objects_remain(cfg, capsys):
    st = make_state(cfg)
    assert remove.run(cfg, st, "local", yes=True) == 1
    assert (cfg.kit_dir / "tutorial.toml").exists()


def test_without_yes_nothing_is_removed(cfg, capsys):
    (cfg.kit_dir / ".tools").mkdir()
    (cfg.kit_dir / remove.MARKER).touch()
    st = make_state(cfg)
    st.forget("snowflake", "F1T_DEMO")
    assert remove.run(cfg, st, "local", yes=False) == 0
    assert "Nothing removed yet" in capsys.readouterr().out
    assert (cfg.kit_dir / ".tools").exists() and cfg.kit_dir.exists()


def test_local_removal_end_to_end(cfg, monkeypatch, tmp_path):
    deleted = []
    monkeypatch.setattr(remove.secrets, "delete", lambda names, n: deleted.append(n) or True)
    (cfg.kit_dir / ".tools" / "uv").mkdir(parents=True)
    (cfg.kit_dir / ".venv").mkdir()
    (cfg.kit_dir / remove.MARKER).touch()
    st = make_state(cfg)
    st.forget("snowflake", "F1T_DEMO")
    st.save()
    assert remove.run(cfg, st, "local", yes=True, keys_dir=tmp_path / "keys") == 0
    assert deleted == ["dbt_token"]
    assert not cfg.kit_dir.exists()


def test_folder_without_marker_is_kept(cfg, tmp_path):
    st = State(cfg.state_path)
    st.record("kit_dir", str(cfg.kit_dir), existed=False)
    with pytest.raises(F1Error, match="not made by the installer"):
        remove.run(cfg, st, "local", yes=True, keys_dir=tmp_path / "keys")
    assert cfg.kit_dir.exists()


def test_folder_inside_git_checkout_is_kept(cfg, tmp_path):
    subprocess.run(["git", "init", "-q", str(cfg.kit_dir.parent)], check=True)
    (cfg.kit_dir / remove.MARKER).touch()
    st = State(cfg.state_path)
    st.record("kit_dir", str(cfg.kit_dir), existed=False)
    with pytest.raises(F1Error, match="git checkout"):
        remove.run(cfg, st, "local", yes=True, keys_dir=tmp_path / "keys")
    assert cfg.kit_dir.exists()


@pytest.mark.parametrize("target", ["~", "/tmp", "..", "../other"])
def test_paths_outside_the_kit_are_refused(cfg, tmp_path, target):
    p = Path(target).expanduser() if target.startswith(("~", "/")) else cfg.kit_dir / target
    with pytest.raises(F1Error, match="refusing"):
        remove.safe_path(p, cfg, keys_dir=tmp_path / "keys")


def test_symlink_escape_is_refused(cfg, tmp_path):
    outside = tmp_path / "precious"
    outside.mkdir()
    (cfg.kit_dir / "link").symlink_to(outside)
    with pytest.raises(F1Error, match="refusing"):
        remove.safe_path(cfg.kit_dir / "link", cfg, keys_dir=tmp_path / "keys")


def test_paths_inside_kit_and_keys_dir_allowed(cfg, tmp_path):
    keys = tmp_path / "keys"
    assert remove.safe_path(cfg.kit_dir / ".venv", cfg, keys_dir=keys) == (cfg.kit_dir / ".venv").resolve()
    assert remove.safe_path(keys / "svc.p8", cfg, keys_dir=keys) == (keys / "svc.p8").resolve()


def make_keys_dir(tmp_path, *names):
    keys = tmp_path / "keys"
    keys.mkdir(mode=0o700)
    for n in names:
        (keys / n).write_text("not a real key")
    return keys


def test_keys_from_an_earlier_run_are_removed_with_the_empty_folder(cfg, tmp_path, monkeypatch):
    monkeypatch.setattr(remove.secrets, "delete", lambda names, n: True)
    keys = make_keys_dir(tmp_path, "f1t_svc.p8", "f1t_svc_pkcs1.pem", "f1t_agent.p8")
    st = State(cfg.state_path)
    st.record("dir", str(keys), existed=True)          # an earlier run made it, so the record keeps it
    st.record("keychain", "dbt_token", existed=False)
    assert remove.run(cfg, st, "local", yes=True, keys_dir=keys) == 0
    assert not keys.exists()


def test_other_files_in_the_keys_folder_are_kept(cfg, tmp_path):
    keys = make_keys_dir(tmp_path, "f1t_svc.p8", "f1t_agent.p8", "f1t2_svc.p8")   # a second copy's key
    st = State(cfg.state_path)
    assert remove.run(cfg, st, "local", yes=True, keys_dir=keys) == 0
    assert [p.name for p in keys.iterdir()] == ["f1t2_svc.p8"]


def test_keys_stay_while_snowflake_objects_remain(cfg, tmp_path, capsys):
    keys = make_keys_dir(tmp_path, "f1t_svc.p8", "f1t_agent.p8")
    st = State(cfg.state_path)
    st.record("snowflake", "F1T_DEMO", existed=False)
    st.record("keychain", "dbt_token", existed=False)
    assert remove.leftover_keys(cfg, st, "local", keys) == []
    assert remove.leftover_keys(cfg, st, "cloud", keys) == []
    assert len(remove.leftover_keys(cfg, st, "all", keys)) == 2      # "all" drops Snowflake first in the same run


def test_plan_lists_leftover_keys_and_removes_nothing(cfg, tmp_path, capsys):
    keys = make_keys_dir(tmp_path, "f1t_svc.p8")
    st = State(cfg.state_path)
    assert remove.run(cfg, st, "local", yes=False, keys_dir=keys) == 0
    out = capsys.readouterr().out
    assert "private key:" in out and "f1t_svc.p8" in out and "only if nothing else is left" in out
    assert (keys / "f1t_svc.p8").exists()


def test_recorded_keys_are_not_listed_twice(cfg, tmp_path):
    keys = make_keys_dir(tmp_path, "f1t_svc.p8")
    st = State(cfg.state_path)
    st.record("file", str(keys / "f1t_svc.p8"), existed=False)
    assert remove.leftover_keys(cfg, st, "local", keys) == []
