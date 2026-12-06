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


def test_setup_explains_when_dbt_refuses_a_second_project(cfg, tmp_path, dbt):
    st = State(tmp_path / "state.json")
    dbt.answers[("GET", "/api/v3/accounts/7/projects/")] = [{"id": 1, "name": "Analytics"}]
    original = dbt.call

    def refuse(method, path, ok404=False, **kw):
        if method == "POST" and path.endswith("/projects/"):
            raise F1Error("dbt said 400: project limit")
        return original(method, path, ok404, **kw)
    dbt.call = refuse
    with pytest.raises(F1Error, match="reuse-project"):
        dbt_platform.setup(cfg, st)
    assert not [i for i in st.installed if i["kind"] == "dbt"]           # nothing recorded, nothing else touched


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
    import tomllib
    codex = tomllib.loads((cfg.kit_dir / ".codex" / "config.toml").read_text())
    assert codex["sandbox_workspace_write"]["network_access"] is True
    assert codex["mcp_servers"]["f1t-analyst"]["command"] == mcp_setup.launcher(cfg)
    assert codex["mcp_servers"]["f1t-analyst"]["env"]["F1_CONTEXT"] == "on"
    agy_cfg = json.loads((cfg.kit_dir / ".agents" / "plugins" / "f1-analyst" / "mcp_config.json").read_text())
    assert list(agy_cfg["mcpServers"]) == ["f1t-analyst"] and agy_cfg["mcpServers"]["f1t-analyst"]["env"]["F1_CONTEXT"] == "on"
    config.set_prefix(cfg.kit_dir, "F1T2")
    mcp_setup.add_tutor(config.load(cfg.kit_dir))
    assert list(json.loads((cfg.kit_dir / ".mcp.json").read_text())["mcpServers"]) == ["f1t2-analyst"]
    codex = tomllib.loads((cfg.kit_dir / ".codex" / "config.toml").read_text())
    assert list(codex["mcp_servers"]) == ["f1t2-analyst"]
    agy_cfg = json.loads((cfg.kit_dir / ".agents" / "plugins" / "f1-analyst" / "mcp_config.json").read_text())
    assert list(agy_cfg["mcpServers"]) == ["f1t2-analyst"]


def test_reuse_adds_branch_environment_and_job_only(cfg, tmp_path, dbt, monkeypatch):
    from f1 import snowflake as sf
    st = State(tmp_path / "state.json")
    monkeypatch.setattr(sf, "account", lambda cfg, st: "ORG-ACCT")
    keys = tmp_path / "svc.p8"
    keys.write_text("-----BEGIN PRIVATE KEY-----\nx\n-----END PRIVATE KEY-----\n")
    monkeypatch.setattr(sf, "key_paths", lambda cfg: {"svc": keys})
    a = "/api/v3/accounts/7"
    dbt.answers.update({
        ("GET", f"{a}/projects/"): [{"id": 1, "name": "Analytics"}],
        ("GET", f"{a}/projects/1/"): {"id": 1, "name": "Analytics", "repository_id": 99},
        ("POST", f"{a}/connections/"): {"id": 11},
        ("POST", f"{a}/projects/1/credentials/"): {"id": 12},
        ("POST", f"{a}/projects/1/environments/"): {"id": 13},
        ("POST", "/api/v2/accounts/7/jobs/"): {"id": 14},
    })
    dbt_platform.setup(cfg, st, reuse=True)
    posts = {path: body for m, path, body in dbt.calls if m == "POST"}
    assert f"{a}/projects/" not in posts and f"{a}/projects/1/" not in posts      # their project untouched
    assert not any("managed-repositories" in p for p in posts)
    env = posts[f"{a}/projects/1/environments/"]
    assert env["custom_branch"] == "f1-tutorial" and env["use_custom_branch"] and "deployment_type" not in env
    assert posts["/api/v2/accounts/7/jobs/"]["execute_steps"] == ['dbt build --vars \'{"f1_prefix": "F1T"}\'']
    assert st.find("dbt", "project:1")["existed"] is True
    order = [i["id"] for i in remove.plan(st, "cloud")]
    assert order == ["job:14", "environment:13", "connection:11"]                  # never the project


def test_branch_refuses_main_and_needs_reuse(cfg, tmp_path, dbt):
    st = State(tmp_path / "state.json")
    with pytest.raises(F1Error, match="not main"):
        dbt_platform.set_branch(cfg, st, "main")
    with pytest.raises(F1Error, match="reuse-project"):
        dbt_platform.set_branch(cfg, st, "alc168-patch-1")


def test_copy_to_clipboard_takes_text_or_file(tmp_path, monkeypatch):
    from f1 import snowflake as sf
    got = []
    monkeypatch.setattr(sf.subprocess, "run", lambda cmd, input, check: got.append(input))
    f = tmp_path / "a.txt"
    f.write_text("from file")
    sf.copy_to_clipboard(f)
    sf.copy_to_clipboard("from text")
    assert got == [b"from file", b"from text"]


def test_project_file_skips_the_projects_own_models():
    from f1 import dbt_platform as dp
    from types import SimpleNamespace
    text = dp.files(SimpleNamespace(names=SimpleNamespace(prefix="F1T")))["dbt_project.yml"]
    for key in ("model-paths", "macro-paths", "test-paths"):
        assert f'{key}: ["{dp.UNUSED_DIR}"]' in text
    assert "f1_prefix: F1T" in text


def test_macro_grants_the_analyst_the_f1_schema():
    from pathlib import Path
    sql = (Path(__file__).parents[1] / "dbt/macros/publish_agents_schema.sql").read_text()
    assert "grant usage on schema {{ target.database }}.{{ target.schema }} to role" in sql


def test_preflight_dbt_suggests_delete_for_empty_and_reuse_for_used(cfg, tmp_path, dbt):
    from f1 import preflight
    st = State(tmp_path / "state.json")
    dbt.answers[("GET", "/api/v3/accounts/7/projects/")] = [{"id": 1, "name": "Analytics"}]
    lines = preflight.dbt_account(cfg, st)
    assert "DELETE it" in lines[-2] and "Analytics" in lines[-2]
    dbt.answers[("GET", "/api/v3/accounts/7/projects/1/environments/")] = [{"id": 3}]
    lines = preflight.dbt_account(cfg, st)
    assert "REUSE it" in lines[-2]
    assert not [c for c in dbt.calls if c[0] != "GET"]                          # read-only
    st.record("dbt", "project:1", existed=True, type="dbt_project", name="Analytics", reused=True)
    assert "already reusing Analytics" in preflight.dbt_account(cfg, st)[-1]


def test_consent_only_in_autonomous_mode(cfg, tmp_path):
    from argparse import Namespace
    from f1 import cli
    st = State(tmp_path / "state.json")
    with pytest.raises(F1Error, match="autonomous"):
        cli.cmd_consent(cfg, st, Namespace())
    cli.cmd_mode(cfg, st, Namespace(mode="autonomous"))
    cli.cmd_consent(cfg, st, Namespace())
    st = State(tmp_path / "state.json")
    assert st.data["mode"] == "autonomous" and "Fivetran" in st.fact("autonomous_consent")["covers"]


def test_nondefault_prefix_applies_to_dbt_job_and_model_grants(cfg):
    import json
    import shlex
    from f1 import config
    config.set_prefix(cfg.kit_dir, 'F1T2')
    custom = config.load(cfg.kit_dir)
    project = dbt_platform.files(custom)['dbt_project.yml']
    assert 'select: ["F1T2_ANALYST"]' in project
    command = shlex.split(dbt_platform._job(custom, 7, 1, 2)['execute_steps'][0])
    assert command[:3] == ['dbt', 'build', '--vars']
    assert json.loads(command[3]) == {'f1_prefix': 'F1T2'}


def test_comparison_groups_modes_counts_failures_and_keeps_old_comparisons(cfg):
    import json
    import time
    ident = mcp_setup.experiment_start(cfg)
    with pytest.raises(F1Error, match='already active'):
        mcp_setup.experiment_start(cfg)
    log = cfg.kit_dir / 'logs' / 'mcp-calls.jsonl'
    old = time.time() - 1000000
    events = [
        {'t': old, 'pid': 1, 'context': True, 'tool': 'get_context', 'experiment_id': ident, 'outcome': 'ok'},
        {'t': old, 'pid': 1, 'context': True, 'tool': 'run_sql', 'experiment_id': ident, 'outcome': 'ok'},
        {'t': old, 'pid': 2, 'context': False, 'tool': 'run_sql', 'experiment_id': ident, 'outcome': 'error'},
        {'t': old, 'pid': 2, 'context': False, 'tool': 'run_sql', 'experiment_id': 'other', 'outcome': 'ok'},
    ]
    log.write_text('\n'.join(json.dumps(e) for e in events))
    assert mcp_setup.experiment_stop(cfg) == ident
    calls = {s['context']: s for s in mcp_setup.tool_calls(cfg, experiment_id=ident)}
    assert calls[True]['calls']['get_context'] == 1
    assert calls[False]['calls']['run_sql'] == 1 and calls[False]['failed']['run_sql'] == 1
    assert mcp_setup.tool_calls(cfg) == []


def test_codex_comparison_folders_have_opposite_modes(cfg, tmp_path):
    st = State(tmp_path / 'state.json')
    mcp_setup.add_claude(cfg, st)
    assert 'F1_CONTEXT = "on"' in (cfg.kit_dir / 'analyst/.codex/config.toml').read_text()
    assert 'F1_CONTEXT = "off"' in (cfg.kit_dir / 'analyst-no-context/.codex/config.toml').read_text()


def test_readiness_does_not_treat_historical_completion_as_current(cfg, tmp_path):
    from f1 import progress
    st = State(tmp_path / 'state.json')
    st.mark_done(5)
    assert any('coverage is unverified' in line for line in progress.readiness(cfg, st))
    progress.embedding_update(cfg, 'finished', 'Update finished; run check 5 to verify coverage')
    assert any('run check 5' in line for line in progress.readiness(cfg, st))
    progress.embedding_update(cfg, 'verified', 'Search coverage verified')
    assert any('coverage verified' in line for line in progress.readiness(cfg, st))
    assert not any('run check 5' in line for line in progress.readiness(cfg, st))


def test_freshness_reports_new_raw_sync_and_new_model_separately():
    from f1.progress import freshness_lines
    raw = [{'succeeded_at': '2026-12-06T18:29:00Z'}]
    old_model = {'status_humanized': 'Success', 'finished_at': '2026-12-06 16:44:44+00:00'}
    marker = {'status': 'verified', 'completed_at': '2026-12-06T16:55:00+00:00',
              'verified_at': '2026-12-06T16:56:00+00:00'}
    assert any('Models are older' in line for line in freshness_lines(raw, old_model, marker))
    new_model = {'status_humanized': 'Success', 'finished_at': '2026-12-06 18:35:00+00:00'}
    assert any('Document search is older' in line for line in freshness_lines(raw, new_model, marker))
    marker.update(completed_at='2026-12-06T18:40:00+00:00', verified_at='2026-12-06T18:41:00+00:00')
    assert any('coverage verified' in line for line in freshness_lines(raw, new_model, marker))


def test_existing_same_name_project_requires_explicit_reuse(cfg, tmp_path, dbt):
    st = State(tmp_path / 'state.json')
    dbt.answers[('GET', '/api/v3/accounts/7/projects/')] = [
        {'id': 1, 'name': dbt_platform.project_name(cfg)}]
    with pytest.raises(F1Error, match='reuse-project'):
        dbt_platform.setup(cfg, st)
    assert not [call for call in dbt.calls if call[0] == 'POST']
    assert not st.installed


def test_context_failure_is_not_presented_as_a_briefing(monkeypatch):
    monkeypatch.setattr(analyst, 'run_sql', lambda con, sql: 'SQL ERROR: permission denied')
    result = analyst.build_prompt(None, 'F1T2_DEMO')
    assert result.startswith('ERROR: context unavailable: SQL ERROR:')
    assert '## Dataset guidance' not in result


def test_sharing_service_key_requires_explicit_approval(cfg, tmp_path, monkeypatch):
    from argparse import Namespace
    from f1 import cli, fivetran
    st = State(tmp_path / 'state.json')
    mutations = []
    monkeypatch.setattr(fivetran, 'setup', lambda *args, **kwargs: mutations.append('fivetran'))
    monkeypatch.setattr(dbt_platform, 'setup', lambda *args, **kwargs: mutations.append('dbt'))
    with pytest.raises(F1Error, match='approves sending'):
        cli.cmd_ft_setup(cfg, st, Namespace(share_service_key=False, reuse_existing=False))
    with pytest.raises(F1Error, match='approves sending'):
        cli.cmd_dbt_setup(cfg, st, Namespace(share_service_key=False, reuse_project=False))
    assert mutations == []
