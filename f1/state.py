"""Progress plus the install record (state.json). `f1 remove` reverses the record, newest first.

Every item says whether it already existed before the tutorial touched it. Items that already existed are never
removed.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .errors import F1Error

LOCAL_KINDS = ("kit_dir", "dir", "file", "keychain", "mcp", "ollama_model", "app")
CLOUD_KINDS = ("snowflake", "fivetran", "dbt")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def empty() -> dict:
    return {"version": 1, "mode": None, "track": None, "lessons": {}, "answers": {}, "facts": {}, "installed": []}


class State:
    def __init__(self, path: Path):
        self.path = path
        self.data = empty()
        if path.exists():
            try:
                self.data = {**empty(), **json.loads(path.read_text())}
            except json.JSONDecodeError:
                raise F1Error(f"{path.name} is damaged; ask your AI tutor to look at it before going on") from None

    def save(self) -> None:
        """Write atomically, so a crash never leaves a half-written file."""
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".state-", suffix=".json")
        with os.fdopen(fd, "w") as f:
            json.dump(self.data, f, indent=1, sort_keys=True)
            f.write("\n")
        os.replace(tmp, self.path)

    # install record ---------------------------------------------------------------------------------------------
    @property
    def installed(self) -> list[dict]:
        return self.data["installed"]

    def find(self, kind: str, ident: str) -> dict | None:
        return next((i for i in self.installed if i["kind"] == kind and i["id"] == ident), None)

    def record(self, kind: str, ident: str, existed: bool, **extra) -> dict:
        """Add an item once. Re-running a step never duplicates it or flips `existed` to False."""
        if kind not in LOCAL_KINDS + CLOUD_KINDS:
            raise ValueError(f"unknown kind {kind}")
        item = self.find(kind, ident)
        if item is None:
            item = {"kind": kind, "id": ident, "existed": existed, "at": now(), **extra}
            self.installed.append(item)
        else:
            item.update(extra)
        return item

    def forget(self, kind: str, ident: str) -> None:
        self.data["installed"] = [i for i in self.installed if not (i["kind"] == kind and i["id"] == ident)]

    # progress -----------------------------------------------------------------------------------------------------
    def mark_done(self, lesson: int) -> None:
        item = self.data["lessons"].setdefault(str(lesson), {"done_at": now()})
        item["checked_at"] = now()

    def is_done(self, lesson: int) -> bool:
        return str(lesson) in self.data["lessons"]

    def set_answer(self, lesson: int, key: str, text: str) -> None:
        self.data["answers"].setdefault(str(lesson), {})[key] = text

    def set_fact(self, key: str, value) -> None:
        self.data["facts"][key] = value

    def fact(self, key: str):
        return self.data["facts"].get(key)

    def restart_learning(self) -> None:
        """Begin the lessons again without losing installed resources or account settings."""
        self.data["mode"] = None
        self.data["track"] = None
        self.data["lessons"] = {}
        self.data["answers"] = {}
        for key in ("introduced", "openf1_peek", "autonomous_consent"):
            self.data["facts"].pop(key, None)
