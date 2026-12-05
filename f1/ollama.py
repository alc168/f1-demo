"""Lesson 5: Ollama, a free app that runs AI models on this Mac, and the nomic-embed-text model.

No admin rights: the app is unzipped into ~/Applications and its built-in server runs in the background as the
learner (no menu-bar app, no command-line install). If Ollama is already installed or running, it is used as it
is and marked as already there, so removal leaves it alone.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import requests

from . import embed as emb
from .config import Config
from .errors import F1Error
from .state import State

VERSION = "0.40.21"
URL = f"https://github.com/ollama/ollama/releases/download/v{VERSION}/Ollama-darwin.zip"
SHA256 = "b5e12ce96e2d391271a1561d03a486b91691e96fd32d232c20d638fcdb509077"
USER_APP = Path.home() / "Applications" / "Ollama.app"
SYSTEM_APP = Path("/Applications/Ollama.app")
MODELS_DIR = Path.home() / ".ollama" / "models"


def running() -> bool:
    try:
        return requests.get(f"{emb.ollama_url()}/api/version", timeout=3).ok
    except requests.RequestException:
        return False


def app_path() -> Path | None:
    return next((p for p in (USER_APP, SYSTEM_APP) if p.exists()), None)


def binary(app: Path) -> Path:
    return app / "Contents" / "Resources" / "ollama"


def install(st: State, progress=print) -> Path:
    app = app_path()
    if app:
        st.record("app", str(app), existed=st.find("app", str(app)) is None)
        return app
    USER_APP.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        z = Path(tmp) / "ollama.zip"
        progress(f"Downloading Ollama {VERSION} (about 240 MB)...")
        with requests.get(URL, stream=True, timeout=60) as r:
            r.raise_for_status()
            h = hashlib.sha256()
            with z.open("wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
                    h.update(chunk)
        if h.hexdigest() != SHA256:
            raise F1Error("the Ollama download failed its checksum; try again later")
        subprocess.run(["/usr/bin/ditto", "-x", "-k", str(z), tmp], check=True)
        shutil.move(str(Path(tmp) / "Ollama.app"), USER_APP)
    st.record("app", str(USER_APP), existed=False, version=VERSION)
    st.save()
    return USER_APP


def start(cfg: Config, st: State) -> str:
    """Start Ollama's server in the background, unless one is already answering."""
    if running():
        return "Ollama is already running"
    app = app_path()
    if not app:
        raise F1Error("Ollama isn't installed yet; ask your AI tutor to run: bin/f1 ollama install")
    logs = cfg.kit_dir / "logs"
    logs.mkdir(exist_ok=True)
    with (logs / "ollama.log").open("ab") as log:
        p = subprocess.Popen([str(binary(app)), "serve"], stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                             start_new_session=True, env={**os.environ, "OLLAMA_HOST": "127.0.0.1:11434"})
    (logs / "ollama.pid").write_text(str(p.pid))
    for _ in range(30):
        if running():
            st.set_fact("ollama_started_by_tutorial", True)
            st.save()
            return f"Ollama started in the background (process {p.pid})"
        time.sleep(1)
    raise F1Error("Ollama didn't start; see logs/ollama.log")


def stop(cfg: Config) -> None:
    pid_file = cfg.kit_dir / "logs" / "ollama.pid"
    if pid_file.exists():
        try:
            os.kill(int(pid_file.read_text()), signal.SIGTERM)
        except (ProcessLookupError, ValueError):
            pass
        pid_file.unlink()


def has_model() -> bool:
    try:
        r = requests.get(f"{emb.ollama_url()}/api/tags", timeout=5)
        return any(m.get("name", "").split(":")[0] == emb.MODEL for m in r.json().get("models", []))
    except requests.RequestException:
        return False


def pull(st: State, progress=print) -> str:
    if has_model():
        st.record("ollama_model", emb.MODEL, existed=st.find("ollama_model", emb.MODEL) is None)
        st.save()
        return f"{emb.MODEL} is already on this Mac"
    progress(f"Downloading the {emb.MODEL} model (about 275 MB)...")
    with requests.post(f"{emb.ollama_url()}/api/pull", json={"model": emb.MODEL}, stream=True, timeout=1800) as r:
        r.raise_for_status()
        for _ in r.iter_lines():
            pass
    if not has_model():
        raise F1Error(f"the {emb.MODEL} download didn't finish; run it again")
    st.record("ollama_model", emb.MODEL, existed=False)
    st.save()
    return f"{emb.MODEL} downloaded"


def remove_model(name: str) -> None:
    if running():
        requests.delete(f"{emb.ollama_url()}/api/delete", json={"model": name}, timeout=60)


def remove_app(cfg: Config, path: str) -> None:
    p = Path(path)
    if p != USER_APP:
        raise F1Error(f"refusing to delete {p}: the tutorial only removes {USER_APP}")
    stop(cfg)
    if p.exists():
        shutil.rmtree(p)
