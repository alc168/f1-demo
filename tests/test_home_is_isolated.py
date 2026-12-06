"""The test suite runs with a throwaway HOME, so it can never delete a learner's real keys (see conftest.py)."""
from pathlib import Path

from f1 import config, remove


def test_the_default_keys_folder_is_not_the_real_one():
    assert config.KEYS_DIR.parent == Path.home()
    assert "f1-tests-home-" in str(config.KEYS_DIR)


def test_removing_with_the_default_keys_folder_only_touches_the_throwaway_one(cfg):
    """The scenario that once deleted real keys: remove.run with the default keys_dir."""
    from f1.state import State
    config.KEYS_DIR.mkdir(parents=True, exist_ok=True)
    key = config.KEYS_DIR / "f1t_svc.p8"
    key.write_text("not a real key")
    (cfg.kit_dir / remove.MARKER).touch()
    assert remove.run(cfg, State(cfg.state_path), "local", yes=True) == 0
    assert not key.exists()                    # the throwaway one went, as the feature intends
    assert "f1-tests-home-" in str(key)        # and it was never the real folder
