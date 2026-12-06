import pytest

from f1 import fivetran, remove
from f1.errors import F1Error
from f1.state import State


class FakeApi:
    """Stands in for fivetran.Api: records calls, answers from a dict."""

    def __init__(self, answers=None, items=None):
        self.answers, self.item_lists, self.calls = answers or {}, items or {}, []
        self.deploy_key = "c2VjcmV0a2V5OnNlY3JldA=="

    def call(self, method, path, ok404=False, **kw):
        self.calls.append((method, path))
        return self.answers.get((method, path), {} if method == "DELETE" else None)

    def items(self, path):
        return self.item_lists.get(path, [])


@pytest.fixture
def api(monkeypatch):
    fake = FakeApi()
    monkeypatch.setattr(fivetran, "Api", lambda cfg: fake)
    return fake


def test_names_come_from_prefix(cfg):
    assert fivetran.schema_name(cfg, "openf1") == "f1t_openf1"
    assert fivetran.schema_name(cfg, "documents") == "f1t_documents"


def test_delete_connection_only_with_prefix(cfg, api):
    api.answers[("GET", "/connections/abc")] = {"id": "abc", "schema": "f1_openf1"}     # the live demo's
    with pytest.raises(F1Error, match="refusing"):
        fivetran.delete(cfg, {"kind": "fivetran", "id": "connection:abc", "type": "connection"})
    assert ("DELETE", "/connections/abc") not in api.calls
    api.answers[("GET", "/connections/abc")] = {"id": "abc", "schema": "f1t_openf1"}
    fivetran.delete(cfg, {"kind": "fivetran", "id": "connection:abc", "type": "connection"})
    assert ("DELETE", "/connections/abc") in api.calls


def test_delete_group_only_when_named_and_empty(cfg, api):
    item = {"kind": "fivetran", "id": "group:g1", "type": "group"}
    api.answers[("GET", "/groups/g1")] = {"id": "g1", "name": "Warehouse"}
    with pytest.raises(F1Error, match="refusing"):
        fivetran.delete(cfg, item)
    api.answers[("GET", "/groups/g1")] = {"id": "g1", "name": "F1T_DEMO"}
    api.item_lists["/groups/g1/connections"] = [{"id": "x"}]
    with pytest.raises(F1Error, match="still has"):
        fivetran.delete(cfg, item)
    api.item_lists["/groups/g1/connections"] = []
    fivetran.delete(cfg, item)
    assert ("DELETE", "/groups/g1") in api.calls


def test_already_deleted_is_fine(cfg, api):
    fivetran.delete(cfg, {"kind": "fivetran", "id": "connection:gone", "type": "connection"})
    assert ("DELETE", "/connections/gone") not in api.calls


def test_company_account_refused(cfg, api):
    api.answers[("GET", "/account/info")] = {"account_name": "Big Co"}
    api.item_lists["/groups"] = [{"id": "g1"}]
    api.item_lists["/groups/g1/connections"] = [{"schema": f"s{i}"} for i in range(fivetran.MAX_OTHER_CONNECTIONS + 1)]
    with pytest.raises(F1Error, match="company account"):
        fivetran.guard_account(api, cfg)
    api.item_lists["/groups/g1/connections"] = [{"schema": "f1t_openf1"}, {"schema": "fivetran_metadata"}]
    assert fivetran.guard_account(api, cfg) == "Big Co"


def test_removal_order_connections_then_destination_then_group(cfg):
    st = State(cfg.state_path)
    st.record("fivetran", "group:g1", existed=False, type="group", name="F1T_DEMO")
    st.record("fivetran", "destination:g1", existed=False, type="destination", name="F1T_DEMO")
    st.record("fivetran", "connection:c1", existed=False, type="connection", name="f1t_openf1")
    st.record("fivetran", "connection:c2", existed=False, type="connection", name="f1t_documents")
    st.record("snowflake", "F1T_DEMO", existed=False, type="database")
    ids = [i["id"] for i in remove.plan(st, "cloud")]
    assert ids.index("connection:c1") < ids.index("destination:g1") < ids.index("group:g1")
    assert ids[-1] == "F1T_DEMO"                     # Snowflake last: Fivetran must stop writing first


def test_status_text():
    assert fivetran.describe_status({}) == "not found"
    c = {"paused": False, "status": {"sync_state": "scheduled", "setup_state": "connected"},
         "succeeded_at": "2026-12-05T10:00:00Z"}
    assert "last success 2026-12-05" in fivetran.describe_status(c)


def test_combined_deploy_key_is_split():
    import base64
    combined = base64.b64encode(b"abcDEF123:secretXYZ789").decode()
    assert fivetran.split_combined(combined) == ("abcDEF123", "secretXYZ789")
    assert fivetran.split_combined("abcDEF1234567890") is None          # a plain key
    assert fivetran.split_combined(None) is None


def test_start_needs_the_learners_up_front_agreement(cfg, api, tmp_path):
    st = State(tmp_path / "state.json")
    st.record("fivetran", "connection:c1", existed=False, type="connection", name="f1t_openf1")
    with pytest.raises(F1Error, match="learner's click"):
        fivetran.start(cfg, st)
    assert api.calls == []
    st.set_fact("autonomous_consent", {"at": "now"})
    api.answers[("GET", "/connections/c1")] = {"id": "c1", "paused": True, "status": {"sync_state": "paused"}}
    assert fivetran.start(cfg, st) == ["f1t_openf1: started"]
    assert ("PATCH", "/connections/c1") in api.calls and ("POST", "/connections/c1/sync") in api.calls


def test_preflight_fivetran_says_nothing_to_delete(cfg, api, tmp_path):
    from f1 import preflight
    api.answers[("GET", "/account/info")] = {"account_name": "mine"}
    api.item_lists["/groups"] = [{"id": "g1"}]
    api.item_lists["/groups/g1/connections"] = [{"schema": "salesforce"}]
    lines = preflight.fivetran_account(cfg, State(tmp_path / "state.json"))
    assert lines[0].startswith("Fivetran account: mine") and "nothing needs deleting" in lines[1]


def test_start_skips_a_connection_already_syncing(cfg, api, tmp_path):
    st = State(tmp_path / "state.json")
    st.record("fivetran", "connection:c1", existed=False, type="connection", name="f1t_openf1")
    st.set_fact("autonomous_consent", {"at": "now"})
    api.answers[("GET", "/connections/c1")] = {"id": "c1", "paused": False, "status": {"sync_state": "syncing"}}
    assert fivetran.start(cfg, st) == ["f1t_openf1: already syncing"]
    assert ("POST", "/connections/c1/sync") not in api.calls


def test_account_inventory_reads_each_group_and_fails_closed_on_bad_group(cfg, api):
    api.item_lists['/groups'] = [{'id': 'a'}, {'id': 'b'}]
    api.item_lists['/groups/a/connections'] = [{'schema': 'one'}]
    api.item_lists['/groups/b/connections'] = [{'schema': 'two'}]
    _, connections = fivetran.account_connections(api)
    assert [c['schema'] for c in connections] == ['one', 'two']
    api.item_lists['/groups'].append({'name': 'missing id'})
    with pytest.raises(F1Error, match='without an id'):
        fivetran.account_connections(api)


def test_combined_key_accepts_punctuation():
    import base64
    value = base64.b64encode(b'abc-DEF_123:secret-with-punctuation').decode()
    assert fivetran.split_combined(value) == ('abc-DEF_123', 'secret-with-punctuation')


def test_existing_group_requires_explicit_reuse(cfg, api, tmp_path):
    st = State(tmp_path / 'state.json')
    api.answers[('GET', '/account/info')] = {'account_name': 'mine'}
    api.item_lists['/groups'] = [{'id': 'g1', 'name': cfg.names.fivetran_group}]
    with pytest.raises(F1Error, match='reuse-existing'):
        fivetran.setup(cfg, st)
    assert not [call for call in api.calls if call[0] == 'POST']
    assert not st.installed


# --- Lesson 2 when OpenF1 is locked: the sample data ----------------------------------------------------------------

LOCKED = "OpenF1 is refusing requests: a live F1 session is on (HTTP 401)"


@pytest.fixture
def deployed(cfg, api, tmp_path, monkeypatch):
    """A destination exists; `fivetran deploy` runs are recorded instead of run."""
    import subprocess
    st = State(tmp_path / "state.json")
    st.record("fivetran", "group:g1", existed=False, type="group", name="F1T_DEMO")
    runs = []

    def fake_run(cmd, cwd=None, env=None, **kw):
        runs.append((cmd[cmd.index("--configuration") + 1], cwd.name))
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(fivetran.subprocess, "run", fake_run)
    api.item_lists["/groups/g1/connections"] = [
        {"id": "c1", "schema": "f1t_openf1", "paused": True},
        {"id": "c2", "schema": "f1t_documents", "paused": True},
    ]
    return st, runs


def test_deploy_stops_and_offers_the_sample_when_openf1_is_locked(cfg, api, deployed, monkeypatch):
    from f1 import openf1
    st, runs = deployed
    monkeypatch.setattr(openf1, "probe", lambda: LOCKED)
    with pytest.raises(F1Error) as e:
        fivetran.deploy(cfg, st, "small")
    msg = str(e.value)
    assert "live F1 session" in msg and "SAMPLE" in msg and "deploy --sample" in msg and "Nothing was uploaded" in msg
    assert runs == [] and api.calls == []


def test_deploy_goes_ahead_when_openf1_is_open(cfg, api, deployed, monkeypatch):
    from f1 import openf1
    st, runs = deployed
    monkeypatch.setattr(openf1, "probe", lambda: None)
    fivetran.deploy(cfg, st, "small")
    assert runs == [("configuration.small.json", "openf1"), ("configuration.small.json", "documents")]
    assert st.fact("fivetran_openf1_size") == "small"


def test_sample_deploy_needs_no_openf1_and_uses_the_saved_copy_for_races_only(cfg, api, deployed, monkeypatch):
    from f1 import openf1
    st, runs = deployed

    def boom():
        raise AssertionError("the sample must not depend on OpenF1")
    monkeypatch.setattr(openf1, "probe", boom)
    lines = fivetran.deploy(cfg, st, "sample")
    assert runs == [("configuration.sample.json", "openf1"), ("configuration.small.json", "documents")]
    assert st.fact("fivetran_openf1_size") == "sample" and st.fact("fivetran_documents_size") == "small"
    assert "saved copy of four races" in lines[0]


def test_widen_refuses_while_locked_and_changes_nothing(cfg, api, deployed, monkeypatch):
    from f1 import openf1
    st, runs = deployed
    st.set_fact("fivetran_openf1_size", "sample")
    monkeypatch.setattr(openf1, "probe", lambda: LOCKED)
    with pytest.raises(F1Error, match="only be loaded while OpenF1 is open"):
        fivetran.deploy(cfg, st, "full")
    assert runs == [] and st.fact("fivetran_openf1_size") == "sample"


def test_documents_alone_never_asks_openf1(cfg, api, deployed, monkeypatch):
    from f1 import openf1
    st, runs = deployed
    monkeypatch.setattr(openf1, "probe", lambda: LOCKED)
    fivetran.deploy(cfg, st, "small", which=("documents",))
    assert runs == [("configuration.small.json", "documents")]


def test_probe_says_why_openf1_is_not_serving(monkeypatch):
    import io
    import urllib.error
    from f1 import openf1

    def locked(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(b"{}"))

    def down(req, timeout=0):
        raise urllib.error.URLError("no route")

    def open_(req, timeout=0):
        return io.BytesIO(b"[]")
    monkeypatch.setattr(openf1.urllib.request, "urlopen", locked)
    assert "live F1 session" in openf1.probe()
    monkeypatch.setattr(openf1.urllib.request, "urlopen", down)
    assert "could not reach OpenF1" in openf1.probe()
    monkeypatch.setattr(openf1.urllib.request, "urlopen", open_)
    assert openf1.probe() is None


def test_configurations_say_where_the_race_data_comes_from():
    import json
    from pathlib import Path
    folder = Path(__file__).resolve().parent.parent / "connectors" / "openf1"
    small, full, sample = (json.loads((folder / f"configuration.{n}.json").read_text())
                           for n in ("small", "full", "sample"))
    assert small["data_source"] == "api" and full["data_source"] == "api"
    assert sample["data_source"] == "saved_copy"
    assert {k: v for k, v in sample.items() if k != "data_source"} == \
        {k: v for k, v in small.items() if k != "data_source"}   # the same four races
    assert all(isinstance(v, str) for v in sample.values())      # Fivetran configuration values are strings
