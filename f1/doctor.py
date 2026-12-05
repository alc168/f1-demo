"""`f1 doctor` (is this Mac ready?) and `f1 check N` (is lesson N done?). One green or red line per item."""
from __future__ import annotations

import importlib.util
import platform
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

from . import ui
from .config import Config
from .state import State

Check = tuple[bool, str, str]  # (passed, what, hint when it fails)


def _reachable(url: str) -> bool:
    try:
        urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": "f1-tutorial"}),
                               timeout=10)
        return True
    except urllib.error.HTTPError:
        return True  # the host answered, which is all we need
    except Exception:
        return False


def _in_kit(path: Path, cfg: Config) -> bool:
    return path.resolve().is_relative_to(cfg.kit_dir.resolve())


def doctor_checks(cfg: Config) -> list[Check]:
    free_gb = shutil.disk_usage(Path.home()).free / 1e9
    mac = platform.mac_ver()[0]
    return [
        (sys.platform == "darwin", f"macOS {mac or '?'} on {platform.machine()}", "this tutorial needs a Mac"),
        (free_gb >= 5, f"free disk space {free_gb:.0f} GB", "free up at least 5 GB"),
        (_in_kit(Path(sys.prefix), cfg), "Python runs from the tutorial folder (not the system one)",
         "ask Claude to run: bin/f1 setup"),
        (Path("/usr/bin/security").exists(), "Keychain tool present", "unusual Mac setup; ask for help"),
        (_reachable("https://api.openf1.org/v1/meetings?year=2025&country_name=Monaco"), "OpenF1 API reachable",
         "check the internet connection or VPN"),
        (_reachable("https://pypi.org/simple/"), "Python package index reachable", "check the internet connection"),
    ]


# lesson checks --------------------------------------------------------------------------------------------------

PACKAGES = ["snowflake.connector", "cryptography", "fivetran_connector_sdk", "mcp", "requests"]


def check_0(cfg: Config, st: State) -> list[Check]:
    uv = cfg.kit_dir / ".tools" / "uv" / "uv"
    uv_ok = uv.exists() and subprocess.run([str(uv), "--version"], capture_output=True).returncode == 0
    missing = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
    peek = st.fact("openf1_peek")
    return [
        (uv_ok, "uv installed inside the tutorial folder", "ask Claude to run: bin/f1 setup"),
        (sys.version_info[:2] == (3, 12) and _in_kit(Path(sys.prefix), cfg),
         f"Python {platform.python_version()} in the tutorial folder", "ask Claude to run: bin/f1 setup"),
        (not missing, "Python packages installed" + (f" (missing: {', '.join(missing)})" if missing else ""),
         "ask Claude to run: bin/f1 setup"),
        (True, f"settings read: prefix {cfg.prefix}", ""),
        (bool(peek), "asked OpenF1 a live question" + (f" ({peek['source']}: {peek['winner_name']} won)"
                                                         if peek else ""),
         "ask Claude to run: bin/f1 peek"),
    ]


CHECKS: dict[int, Callable[[Config, State], list[Check]]] = {0: check_0}


def show(checks: list[Check]) -> bool:
    for passed, what, hint in checks:
        ui.ok(what) if passed else ui.bad(what, hint)
    return all(c[0] for c in checks)
