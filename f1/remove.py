"""`f1 remove`: undo what the install record says the tutorial created, newest first.

Safety rules, enforced here and tested in tests/test_remove.py:
- Only items with existed == False are removed.
- Files and folders are removed only inside the tutorial folder or ~/.f1-tutorial.
- The tutorial folder itself is removed only if it has the `.f1-installed` marker (written by the installer, never
  present in the builder's repo) and is not inside a git checkout.
- Without --yes nothing happens: the plan is printed so Claude can confirm it with the learner.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from . import secrets, ui
from .config import KEYS_DIR, Config
from .errors import F1Error
from .state import CLOUD_KINDS, LOCAL_KINDS, State

MARKER = ".f1-installed"


def plan(st: State, scope: str) -> list[dict]:
    kinds = {"local": LOCAL_KINDS, "cloud": CLOUD_KINDS, "all": LOCAL_KINDS + CLOUD_KINDS}[scope]
    items = [i for i in reversed(st.installed) if i["kind"] in kinds and not i["existed"]]
    # cloud first, then local; the tutorial folder always last
    items.sort(key=lambda i: (i["kind"] in LOCAL_KINDS, i["kind"] == "kit_dir"))
    return items


def describe(item: dict) -> str:
    label = {"kit_dir": "tutorial folder", "dir": "folder", "file": "file", "keychain": "Keychain entry",
             "mcp": "MCP registration", "ollama_model": "Ollama model", "app": "app"}.get(item["kind"], item["kind"])
    return f"{label}: {item['id']}"


def safe_path(path: Path, cfg: Config, keys_dir: Path = KEYS_DIR) -> Path:
    p = path.expanduser().resolve()
    roots = [cfg.kit_dir.resolve(), keys_dir.expanduser().resolve()]
    if p == Path.home().resolve() or not any(p == r or p.is_relative_to(r) for r in roots):
        raise F1Error(f"refusing to delete {p}: it is outside the tutorial folder and ~/.f1-tutorial")
    return p


def _in_git_checkout(path: Path) -> bool:
    return any((d / ".git").exists() for d in [path, *path.parents])


def remove_item(item: dict, cfg: Config, keys_dir: Path = KEYS_DIR) -> None:
    kind, ident = item["kind"], item["id"]
    if kind == "keychain":
        secrets.delete(cfg.names, ident)
    elif kind in ("dir", "file"):
        p = safe_path(Path(ident), cfg, keys_dir)
        if p == cfg.kit_dir.resolve():
            raise F1Error("the tutorial folder is removed only as the last step")
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    elif kind == "kit_dir":
        p = cfg.kit_dir.resolve()
        if Path(ident).resolve() != p:
            raise F1Error(f"install record names a different tutorial folder ({ident}); not deleting")
        if not (p / MARKER).exists() or _in_git_checkout(p):
            raise F1Error("this folder was not made by the installer (no marker, or a git checkout); not deleting")
        shutil.rmtree(p)
    else:
        raise F1Error(f"removing {kind} items is not built yet")


def run(cfg: Config, st: State, scope: str, yes: bool, keep_cloud: bool = False) -> int:
    if scope == "local" and not keep_cloud:
        left = [i for i in plan(st, "cloud")]
        if left:
            ui.bad(f"{len(left)} cloud objects are still recorded", "remove them first (f1 remove --cloud), "
                   "or pass --keep-cloud to leave them")
            return 1
    items = plan(st, scope)
    if not items:
        ui.ok(f"nothing to remove ({scope})")
        return 0
    if not yes:
        print(f"This would remove, in this order ({scope}):")
        for n, item in enumerate(items, 1):
            ui.info(f"{n}. {describe(item)}")
        print("Nothing removed yet. Run again with --yes after the learner agrees.")
        return 0
    for item in items:
        remove_item(item, cfg)
        ui.ok(f"removed {describe(item)}")
        if item["kind"] != "kit_dir":
            st.forget(item["kind"], item["id"])
            st.save()
    return 0
