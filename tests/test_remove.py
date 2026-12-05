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


def test_local_removal_end_to_end(cfg, monkeypatch):
    deleted = []
    monkeypatch.setattr(remove.secrets, "delete", lambda names, n: deleted.append(n) or True)
    (cfg.kit_dir / ".tools" / "uv").mkdir(parents=True)
    (cfg.kit_dir / ".venv").mkdir()
    (cfg.kit_dir / remove.MARKER).touch()
    st = make_state(cfg)
    st.forget("snowflake", "F1T_DEMO")
    st.save()
    assert remove.run(cfg, st, "local", yes=True) == 0
    assert deleted == ["dbt_token"]
    assert not cfg.kit_dir.exists()


def test_folder_without_marker_is_kept(cfg):
    st = State(cfg.state_path)
    st.record("kit_dir", str(cfg.kit_dir), existed=False)
    with pytest.raises(F1Error, match="not made by the installer"):
        remove.run(cfg, st, "local", yes=True)
    assert cfg.kit_dir.exists()


def test_folder_inside_git_checkout_is_kept(cfg):
    subprocess.run(["git", "init", "-q", str(cfg.kit_dir.parent)], check=True)
    (cfg.kit_dir / remove.MARKER).touch()
    st = State(cfg.state_path)
    st.record("kit_dir", str(cfg.kit_dir), existed=False)
    with pytest.raises(F1Error, match="git checkout"):
        remove.run(cfg, st, "local", yes=True)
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
