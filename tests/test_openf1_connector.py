"""The OpenF1 connector's saved-copy fallback (connectors/openf1/connector.py), against a fake API and a fake copy."""
import gzip
import importlib.util
import json
from pathlib import Path

import pytest
import requests

CONNECTOR = Path(__file__).resolve().parents[1] / "connectors" / "openf1" / "connector.py"


@pytest.fixture
def conn(monkeypatch):
    spec = importlib.util.spec_from_file_location("openf1_connector", CONNECTOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    written = {"upsert": [], "checkpoint": 0}

    class FakeOp:
        @staticmethod
        def upsert(table, data):
            written["upsert"].append((table, data))

        @staticmethod
        def checkpoint(state):
            written["checkpoint"] += 1

    class FakeLog:
        warnings = []

        @staticmethod
        def info(msg):
            pass

        @classmethod
        def warning(cls, msg):
            cls.warnings.append(msg)

    monkeypatch.setattr(mod, "op", FakeOp)
    monkeypatch.setattr(mod, "log", FakeLog)
    monkeypatch.setattr(mod.time, "sleep", lambda s: None)
    mod.written = written
    mod.FakeLog = FakeLog
    return mod


MEETING = {"meeting_key": 1, "year": 2025}
SESSIONS = [
    {"meeting_key": 1, "session_key": 10, "session_name": "Qualifying", "date_start": "2025-01-01T10:00:00+00:00",
     "date_end": "2025-01-01T11:00:00+00:00"},
    {"meeting_key": 1, "session_key": 11, "session_name": "Race", "date_start": "2025-01-02T10:00:00+00:00",
     "date_end": "2025-01-02T12:00:00+00:00"},
]
WEATHER = [{"session_key": 11, "date": "2025-01-02T10:00:00+00:00", "rainfall": 0}]


def save(folder, rel, rows):
    path = folder / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(rows, f)


@pytest.fixture
def snapshot(tmp_path):
    save(tmp_path, "meetings-2025.json.gz", [MEETING])
    save(tmp_path, "sessions-2025.json.gz", SESSIONS)
    save(tmp_path, "weather-11.json.gz", WEATHER)
    return tmp_path


class Answer:
    def __init__(self, status, rows=None):
        self.status_code, self.rows, self.headers = status, rows, {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}", response=self)

    def json(self):
        return self.rows


def fake_api(monkeypatch, answer):
    calls = []

    def get(self, url, params=None, timeout=None):
        calls.append(url.rsplit("/", 1)[-1])
        return answer(url.rsplit("/", 1)[-1], params)

    monkeypatch.setattr(requests.Session, "get", get)
    return calls


def test_locked_api_falls_back_to_saved_copy(conn, snapshot, monkeypatch):
    calls = fake_api(monkeypatch, lambda endpoint, params: Answer(401))
    c = conn.Client(snapshot=snapshot)
    assert c.get("weather", session_key=11) == WEATHER and c.from_snapshot
    assert c.get("sessions", year=2025) == SESSIONS
    assert calls == ["weather"], "after one 401 the rest of the sync reads the copy without asking again"
    assert "401" in conn.FakeLog.warnings[-1]


def test_open_api_is_used_and_not_marked(conn, snapshot, monkeypatch):
    fake_api(monkeypatch, lambda endpoint, params: Answer(200, [{"from": "api"}]))
    c = conn.Client(snapshot=snapshot)
    assert c.get("weather", session_key=11) == [{"from": "api"}] and not c.from_snapshot


def test_missing_from_copy_says_so(conn, snapshot, monkeypatch):
    fake_api(monkeypatch, lambda endpoint, params: Answer(401))
    with pytest.raises(conn.Unavailable, match="four races"):
        conn.Client(snapshot=snapshot).get("weather", session_key=999)


def test_api_only_never_uses_copy(conn, snapshot, monkeypatch):
    fake_api(monkeypatch, lambda endpoint, params: Answer(401))
    with pytest.raises(conn.Unavailable, match="data_source is api"):
        conn.Client(data_source="api", snapshot=snapshot).get("weather", session_key=11)


def test_saved_copy_mode_never_calls_api(conn, snapshot, monkeypatch):
    calls = fake_api(monkeypatch, lambda endpoint, params: Answer(200, []))
    assert conn.Client(data_source="saved_copy", snapshot=snapshot).get("weather", session_key=11) == WEATHER
    assert calls == []


def test_404_is_still_an_empty_endpoint(conn, snapshot, monkeypatch):
    fake_api(monkeypatch, lambda endpoint, params: Answer(404))
    with pytest.raises(requests.HTTPError):
        conn.Client(snapshot=snapshot).get("weather", session_key=11)


def test_update_marks_saved_copy_rows_in_sync_status(conn, snapshot, monkeypatch):
    fake_api(monkeypatch, lambda endpoint, params: Answer(401))
    monkeypatch.setattr(conn, "SNAPSHOT", snapshot)
    monkeypatch.setattr(conn, "typed_row", lambda endpoint, row: {**row, "_k": json.dumps(row, sort_keys=True)})
    monkeypatch.setattr(conn, "DEFINITIONS", {e: {"primary_key": ["_k"]} for e in conn.DEFINITIONS})
    state = {}
    conn.update({"years": "2025", "meeting_keys": "1", "endpoints": "weather"}, state)
    statuses = {(d["endpoint"], d["scope"]): d["status"] for t, d in conn.written["upsert"] if t == "sync_status"}
    assert statuses == {("meetings", "2025"): "available_saved_copy", ("sessions", "2025"): "available_saved_copy",
                        ("weather", "11"): "available_saved_copy"}
    assert ("weather", WEATHER[0]) in [(t, {k: v for k, v in d.items() if k != "_k"}) for t, d in
                                       conn.written["upsert"]]


def test_unknown_data_source_is_refused(conn):
    with pytest.raises(ValueError, match="data_source"):
        conn.Client(data_source="maybe")


def test_snapshot_file_names_match_the_fetch_script(conn, tmp_path):
    save(tmp_path, "laps-11.json.gz", [])
    save(tmp_path, "meetings-2025.json.gz", [])
    assert conn.snapshot_file("laps", {"session_key": 11}, tmp_path).name == "laps-11.json.gz"
    assert conn.snapshot_file("meetings", {"year": 2025}, tmp_path).name == "meetings-2025.json.gz"
    assert conn.snapshot_file("laps", {"session_key": 11, "driver_number": 4}, tmp_path) is None
    script = (Path(__file__).resolve().parents[2] / "dev" / "snapshot_openf1.py")
    if script.exists():
        text = script.read_text()
        assert 'f"meetings-{year}.json.gz"' in text and 'f"{endpoint}-{key}.json.gz"' in text


def test_saved_copy_folder_is_flat(conn):
    # fivetran deploy refuses a folder named "drivers" (custom drivers) and skips "lib" and "include"
    folders = [p.name for p in conn.SNAPSHOT.iterdir() if p.is_dir()]
    assert folders == [], folders


def test_sample_configuration_loads_the_four_races_from_the_bundled_copy_with_no_network(conn, monkeypatch):
    """The real sample configuration, the real saved copy, the real table definitions: no request leaves the machine."""
    def no_network(self, url, params=None, timeout=None):
        raise AssertionError(f"the sample must not call OpenF1 ({url})")
    monkeypatch.setattr(requests.Session, "get", no_network)
    configuration = json.loads((CONNECTOR.parent / "configuration.sample.json").read_text())
    conn.update(configuration, {})
    rows = conn.written["upsert"]
    status = [d for t, d in rows if t == "sync_status"]
    assert status and all(d["status"].endswith("_saved_copy") for d in status)
    races = {d["session_key"] for d in status if d["endpoint"] == "session_result"}
    assert len(races) == 4 and 9896 in races                      # 9896 is the Singapore race (Lesson 2's winner)
    winner = [d for t, d in rows if t == "session_result" and d["session_key"] == 9896 and d["position"] == 1]
    assert len(winner) == 1 and isinstance(winner[0]["driver_number"], int)   # a car number, as the API says
    assert {t for t, _ in rows} >= {"meetings", "sessions", "drivers", "laps", "session_result", "starting_grid",
                                    "weather", "sync_status"}
