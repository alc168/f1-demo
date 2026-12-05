import json

from f1 import openf1


def test_summary_from_saved_copy():
    s = openf1.summarise(json.loads(openf1.SAMPLE.read_text()))
    assert (s["winner_name"], s["winner_number"], s["team"]) == ("Lando Norris", 4, "McLaren")
    assert s["race"] == "British Grand Prix 2025" and s["date"] == "2025-07-06"
    assert s["rain_readings"] == 28 and s["weather_readings"] == 155


def test_refusal_falls_back_to_saved_copy(monkeypatch, capsys):
    def refuse():
        raise openf1.Refused("OpenF1 is refusing requests: a live F1 session is on (HTTP 401)")
    monkeypatch.setattr(openf1, "fetch_live", refuse)
    raw, s, source = openf1.peek()
    assert source == "saved copy" and s["winner_name"] == "Lando Norris"
    assert "live F1 session" in capsys.readouterr().out
