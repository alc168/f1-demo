import os
import sys
import tempfile
from pathlib import Path

import pytest

# The tests must never touch the real ~/.f1-tutorial (the learner's private keys) or anything else under the real
# home folder: some code paths default to it (config.KEYS_DIR is Path.home() / ".f1-tutorial", read once when f1 is
# imported), and a removal test once deleted a learner's keys that way. So point HOME at a throwaway folder before
# f1 is imported.
_TEST_HOME = tempfile.mkdtemp(prefix="f1-tests-home-")
os.environ["HOME"] = _TEST_HOME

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
