import pytest

from f1 import analyst, dbt_platform, mcp_setup, remove, search
from f1.errors import F1Error
from f1.state import State


# dbt platform ------------------------------------------------------------------------------------------------------

class FakeDbt:
    def __init__(self, answers=None):
        self.answers, self.calls = answers or {}, []

    def call(self, method, path, ok404=False, **kw):
        self.calls.append((method, path, kw.get("json")))
        return self.answers.get((method, path))

    def account_id(self, st):
        return 7


@pytest.fixture
def dbt(monkeypatch):
    fake = FakeDbt()
    monkeypatch.setattr(dbt_platform, "Api", lambda cfg, st: fake)
    return fake


def test_host_is_normalised_and_checked():
    assert dbt_platform.normalise_host("https://AB123.us1.dbt.com/deploy/7/projects") == "https://ab123.us1.dbt.com"
    assert dbt_platform.normalise_host("ab123.us1.dbt.com") == "https://ab123.us1.dbt.com"
    for bad in ("https://example.com", "https://www.getdbt.com", ""):
        with pytest.raises(F1Error):
            dbt_platform.normalise_host(bad)


def test_files_use_prefix_and_public_package(cfg):
    f = dbt_platform.files(cfg)
    assert "f1_prefix: F1T" in f["dbt_project.yml"]
    assert "subdirectory: dbt" in f["packages.yml"] and "https://github.com/" in f["packages.yml"]


def test_setup_refuses_when_another_project_exists(cfg, tmp_path, dbt):
    st = State(tmp_path / "state.json")
    dbt.answers[("GET", "/api/v3/accounts/7/projects/")] = [{"id": 1, "name": "Analytics"}]
    with pytest.raises(F1Error, match="only one"):
        dbt_platform.setup(cfg, st)
    assert not [c for c in dbt.calls if c[0] == "POST"]


def test_delete_only_tutorial_names(cfg, tmp_path, dbt):
    st = State(tmp_path / "state.json")
    item = {"kind": "dbt", "id": "project:5", "type": "dbt_project", "name": "Analytics"}
    with pytest.raises(F1Error, match="refusing"):
        dbt_platform.delete(cfg, st, item)
    item["name"] = dbt_platform.project_name(cfg)
    dbt.answers[("GET", "/api/v3/accounts/7/projects/5/")] = {"id": 5, "name": "renamed"}
    with pytest.raises(F1Error, match="now called"):
        dbt_platform.delete(cfg, st, item)
    dbt.answers[("GET", "/api/v3/accounts/7/projects/5/")] = {"id": 5, "name": dbt_platform.project_name(cfg)}
    dbt_platform.delete(cfg, st, item)
    assert ("DELETE", "/api/v3/accounts/7/projects/5/", None) in dbt.calls


def test_dbt_connection_removed_after_project(tmp_path):
    st = State(tmp_path / "state.json")
    st.record("snowflake", "F1T_DEMO", existed=False, type="database")
    st.record("dbt", "project:5", existed=False, type="dbt_project")
    st.record("dbt", "connection:9", existed=False, type="dbt_connection")
    st.record("dbt", "job:3", existed=False, type="dbt_job")
    order = [i["id"] for i in remove.plan(st, "cloud")]
    assert order.index("project:5") < order.index("connection:9") < order.index("F1T_DEMO")


# Codex config ------------------------------------------------------------------------------------------------------

def test_codex_block_added_and_removed_cleanly(cfg, tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('model = "x"\n\n[mcp_servers.other]\ncommand = "y"\n')
    st = State(tmp_path / "state.json")
    mcp_setup.add_codex(cfg, st, path)
    mcp_setup.add_codex(cfg, st, path)            # re-run: still one block
    text = path.read_text()
    assert text.count("[mcp_servers.f1t-analyst]") == 1 and "[mcp_servers.other]" in text
    mcp_setup.remove_codex(st.find("mcp", "codex:f1t-analyst"))
    assert path.read_text() == 'model = "x"\n\n[mcp_servers.other]\ncommand = "y"\n'


def test_codex_entry_not_ours_is_left_alone(cfg, tmp_path):
    path = tmp_path / "config.toml"
    path.write_text("[mcp_servers.f1t-analyst]\ncommand = \"mine\"\n")
    with pytest.raises(F1Error, match="not touching"):
        mcp_setup.add_codex(cfg, State(tmp_path / "state.json"), path)


def test_codex_file_made_by_us_is_deleted(cfg, tmp_path):
    path = tmp_path / "config.toml"
    st = State(tmp_path / "state.json")
    mcp_setup.add_codex(cfg, st, path)
    mcp_setup.remove_codex(st.find("mcp", "codex:f1t-analyst"))
    assert not path.exists()


# analyst and search ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("sql", ["delete from t", "select 1; drop table t", "grant role x to user y",
                                 "update t set a = 1", "use role accountadmin"])
def test_run_sql_refuses_writes(sql):
    assert analyst.run_sql(None, sql).startswith("ERROR")


def test_search_keywords_are_safe():
    words = search.keywords("Article 30's tyre limit; drop table x --")
    assert words and all(k.isalnum() for k in words)
    q = search.sql("rubber limit", "F1T_DEMO", mode="keyword")
    assert "F1T_DEMO.F1." in q and ";" not in q.strip().rstrip(";")


# progress and the tutor's own tools ------------------------------------------------------------------------------

def test_map_marks_the_current_lesson():
    from f1 import progress
    text = progress.map_text(3)
    assert text.count("you are here") == 1 and "dbt" in [l for l in text.splitlines() if "you are here" in l][0]
    assert progress.map_text(6).count("you are here") == 1          # Lesson 6 is the answer stage again
    assert set(progress.DONE) == set(progress.TITLES)


def test_tutor_folder_gets_tools_and_follows_the_prefix(cfg):
    import json
    from f1 import config
    mcp_setup.add_tutor(cfg)
    servers = json.loads((cfg.kit_dir / ".mcp.json").read_text())["mcpServers"]
    assert list(servers) == ["f1t-analyst"] and servers["f1t-analyst"]["env"]["F1_CONTEXT"] == "on"
    local = json.loads((cfg.kit_dir / ".claude" / "settings.local.json").read_text())
    assert local["permissions"]["allow"] == ["mcp__f1t-analyst"]
    config.set_prefix(cfg.kit_dir, "F1T2")
    mcp_setup.add_tutor(config.load(cfg.kit_dir))
    assert list(json.loads((cfg.kit_dir / ".mcp.json").read_text())["mcpServers"]) == ["f1t2-analyst"]
