import subprocess
from argparse import Namespace
from pathlib import Path

import pytest

from f1.cli import cmd_status
from f1.state import State

KIT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(not (KIT / ".venv" / "bin" / "python").exists(), reason="needs bin/f1 setup")
def test_a_folder_called_f1_in_the_current_directory_is_not_imported(tmp_path):
    decoy = tmp_path / "f1"
    decoy.mkdir()
    (decoy / "__init__.py").write_text("")
    (decoy / "__main__.py").write_text("print('DECOY')")
    r = subprocess.run([str(KIT / "bin" / "f1"), "status"], cwd=tmp_path, capture_output=True, text=True)
    assert "DECOY" not in r.stdout
    assert "lesson checks passed" in r.stdout


def test_new_run_status_requires_overview_even_with_old_introduced_flag(cfg, capsys):
    st = State(cfg.state_path)
    st.set_fact("introduced", True)
    cmd_status(cfg, st, Namespace(quick=True))
    output = capsys.readouterr().out
    assert "NEW TUTORIAL RUN" in output
    assert "Offer Fast" in output
    assert "wait for the learner's choice" in output


def test_install_first_status_keeps_build_and_learning_separate(cfg, capsys):
    st = State(cfg.state_path)
    st.record("snowflake", "F1T_DEMO", existed=False, type="database")
    st.record("fivetran", "connection:one", existed=False, type="connection")
    st.record("fivetran", "connection:two", existed=False, type="connection")
    st.record("dbt", "job:one", existed=False, type="dbt_job")
    for lesson in (1, 2, 3, 5):
        st.mark_done(lesson)
    cmd_status(cfg, st, Namespace(quick=True))
    output = capsys.readouterr().out
    assert "Build configured: Snowflake, Fivetran, dbt" in output
    assert "Learning: 4 of 7 lesson checks passed" in output
    assert "Explore the context layer now" in output
    assert "Next: Lesson 0" not in output
