import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from f1 import config  # noqa: E402


@pytest.fixture
def kit(tmp_path):
    """A fake tutorial folder with settings, outside any git checkout."""
    d = tmp_path / "f1-tutorial"
    d.mkdir()
    (d / "tutorial.toml").write_text('[tutorial]\nprefix = "F1T"\n')
    return d


@pytest.fixture
def cfg(kit):
    return config.load(kit)
