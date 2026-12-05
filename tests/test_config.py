import pytest

from f1 import config
from f1.errors import F1Error


def test_names_come_from_prefix(cfg):
    n = cfg.names
    assert (n.database, n.warehouse, n.user_agent) == ("F1T_DEMO", "F1T_WH", "F1T_AGENT")
    assert (n.connection_openf1, n.connection_documents) == ("f1t_openf1", "f1t_documents")
    assert n.mcp_server == "f1t-analyst"
    assert all(name.upper().startswith("F1T_") for name in n.all_cloud_names())


@pytest.mark.parametrize("bad", ["F1", "PC", "f", "1ABC", "F1T_", "A" * 11, "F1-T"])
def test_bad_or_reserved_prefix_refused(bad):
    with pytest.raises(F1Error):
        config.check_prefix(bad)


def test_prefix_is_uppercased(kit):
    (kit / "tutorial.toml").write_text('[tutorial]\nprefix = "abc"\n')
    assert config.load(kit).prefix == "ABC"


def test_live_demo_names_can_never_be_produced(kit):
    (kit / "tutorial.toml").write_text('[tutorial]\nprefix = "F1"\n')
    with pytest.raises(F1Error, match="reserved"):
        config.load(kit)


def test_missing_and_broken_settings_give_friendly_errors(tmp_path):
    with pytest.raises(F1Error, match="missing"):
        config.load(tmp_path)
    (tmp_path / "tutorial.toml").write_text("[tutorial\n")
    with pytest.raises(F1Error, match="typo"):
        config.load(tmp_path)


def test_set_prefix_keeps_comments(kit):
    (kit / "tutorial.toml").write_text('# hello\n[tutorial]\n# names\nprefix = "F1T"\n\n[snowflake]\naccount = ""\n')
    assert config.set_prefix(kit, "f1t2") == "F1T2"
    text = (kit / "tutorial.toml").read_text()
    assert '# names\nprefix = "F1T2"' in text and "[snowflake]" in text
    assert config.load(kit).prefix == "F1T2"


def test_set_prefix_refuses_reserved(kit):
    with pytest.raises(F1Error):
        config.set_prefix(kit, "F1")
    assert config.load(kit).prefix == "F1T"


def test_prefix_command_refuses_once_cloud_objects_exist(cfg):
    from f1 import cli
    from f1.state import State
    st = State(cfg.state_path)
    st.record("snowflake", "F1T_DEMO", existed=False, type="database")
    st.save()

    class A:
        name = "F1T2"
    with pytest.raises(F1Error, match="remove them first"):
        cli.cmd_prefix(cfg, st, A())
