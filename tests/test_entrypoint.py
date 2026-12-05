import subprocess
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(not (KIT / ".venv" / "bin" / "python").exists(), reason="needs bin/f1 setup")
def test_a_folder_called_f1_in_the_current_directory_is_not_imported(tmp_path):
    decoy = tmp_path / "f1"
    decoy.mkdir()
    (decoy / "__init__.py").write_text("")
    (decoy / "__main__.py").write_text("print('DECOY')")
    r = subprocess.run([str(KIT / "bin" / "f1"), "status"], cwd=tmp_path, capture_output=True, text=True)
    assert "DECOY" not in r.stdout
    assert "lessons done" in r.stdout
