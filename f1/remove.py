"""`f1 remove`: undo what the install record says the tutorial created, newest first.

Safety rules, enforced here and tested in tests/test_remove.py:
- Only items with existed == False are removed.
- Files and folders are removed only inside the tutorial folder or ~/.f1-tutorial.
- The tutorial folder itself is removed only if it has the `.f1-installed` marker (written by the installer, never
  present in the builder's repo) and is not inside a git checkout.
- Without --yes nothing happens: the plan is printed so the tutor can confirm it with the learner.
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
    # cloud first (Snowflake after Fivetran and dbt, which write into it), then local; the tutorial folder last
    # a dbt connection goes after the dbt project whose environments use it
    items.sort(key=lambda i: (i["kind"] in LOCAL_KINDS, i["kind"] == "snowflake", i.get("type") == "dbt_connection",
                              i["kind"] == "kit_dir"))
    return items


def describe(item: dict) -> str:
    if item["kind"] == "snowflake":
        return f"Snowflake {item.get('type', 'object')}: {item['id']}"
    if item["kind"] == "dbt":
        return f"dbt {item.get('type', 'object')[4:]}: {item.get('name', '')} ({item['id'].split(':', 1)[-1]})"
    if item["kind"] == "fivetran":
        return f"Fivetran {item.get('type', 'object')}: {item.get('name', '')} ({item['id'].split(':', 1)[-1]})"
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
    elif kind == "ollama_model":
        from . import ollama
        ollama.remove_model(ident)
    elif kind == "app":
        from . import ollama
        ollama.remove_app(cfg, ident)
    elif kind == "mcp":
        from . import mcp_setup
        if ident.startswith("codex:"):
            mcp_setup.remove_codex(item)
    elif kind == "fivetran":
        from . import fivetran
        fivetran.delete(cfg, item)
    elif kind == "dbt":
        from . import dbt_platform
        from .state import State
        dbt_platform.delete(cfg, State(cfg.state_path), item)
    elif kind == "kit_dir":
        p = cfg.kit_dir.resolve()
        if Path(ident).resolve() != p:
            raise F1Error(f"install record names a different tutorial folder ({ident}); not deleting")
        if not (p / MARKER).exists() or _in_git_checkout(p):
            raise F1Error("this folder was not made by the installer (no marker, or a git checkout); not deleting")
        shutil.rmtree(p)
    else:
        raise F1Error(f"removing {kind} items is not built yet")


def remove_snowflake(cfg: Config, st: State, items: list[dict], done: bool) -> bool:
    """Dropping Snowflake objects needs an admin, so the learner runs the teardown SQL in Snowsight. We only forget
    the records once the service user (dropped last) can no longer sign in, or the learner confirmed it ran."""
    from . import snowflake as sf
    if not done:
        try:
            done = sf.is_gone(cfg, st)
        except F1Error as e:
            ui.info(f"can't check Snowflake yet: {e}")
    if not done:
        path = sf.write_teardown(cfg, items)
        ui.bad(f"the Snowflake objects are still there; teardown SQL written: {path}",
               "the learner runs it in a Snowsight worksheet (Run All), then run this command again")
        return False
    for item in items:
        st.forget(item["kind"], item["id"])
        ui.ok(f"removed {describe(item)}")
    st.save()
    return True


def run(cfg: Config, st: State, scope: str, yes: bool, keep_cloud: bool = False,
        snowflake_done: bool = False) -> int:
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
        if any(i["kind"] == "snowflake" for i in items):
            print("Snowflake objects are dropped by a teardown SQL that the learner runs in Snowsight (Run All).")
        print("Nothing removed yet. Run again with --yes after the learner agrees.")
        return 0
    sf_items = [i for i in items if i["kind"] == "snowflake"]
    for item in items:
        if item["kind"] == "snowflake":
            if item is sf_items[0] and not remove_snowflake(cfg, st, sf_items, snowflake_done):
                return 1
            continue
        remove_item(item, cfg)
        ui.ok(f"removed {describe(item)}")
        if item["kind"] != "kit_dir":
            st.forget(item["kind"], item["id"])
            st.save()
    return 0
