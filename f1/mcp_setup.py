"""Lesson 4 and 6: give Claude Code and Codex the analyst's tools (MCP), and take them away again.

Claude Code: two small folders inside the tutorial folder, each with a project `.mcp.json`:
  analyst/             the analyst with the context layer
  analyst-no-context/  the same tools with the context hidden (for the experiment)
They go when the tutorial folder goes. Codex: one block in ~/.codex/config.toml between marker lines, removed by
`bin/f1 remove`. Nothing else in that file is touched. The tutorial folder also gets its own `.codex/config.toml`
(network access and the analyst's tools for Codex chats opened there), which goes with the folder.
"""
from __future__ import annotations

import json
import time
import uuid
from collections import defaultdict
from pathlib import Path

from .config import Config
from .errors import F1Error
from .state import State

CODEX_CONFIG = Path.home() / ".codex" / "config.toml"

ANALYST_CLAUDE_MD = """# F1 analyst

You are an F1 data analyst. Answer only from the `{server}` MCP tools: call `get_context` first, then `run_sql` for
numbers and `search_documents` for quotes, rules and definitions. Ground every number in a query result, never in
memory. Show the SQL you ran. Don't read or edit files in this folder; it exists only to hold the tool settings.
"""


def launcher(cfg: Config) -> str:
    return str((cfg.kit_dir / "bin" / "f1-mcp").resolve())


def _write_antigravity_plugin(folder: Path, cfg: Config, context: str) -> None:
    """Write a workspace-scoped Antigravity plugin so sessions opened in `folder` load the analyst MCP tools."""
    server = cfg.names.mcp_server
    plugin_dir = folder / ".agents" / "plugins" / "f1-analyst"
    plugin_dir.mkdir(parents=True, exist_ok=True)
    (plugin_dir / "plugin.json").write_text(json.dumps({"name": "f1-analyst"}, indent=2) + "\n")
    (plugin_dir / "mcp_config.json").write_text(json.dumps({"mcpServers": {server: {
        "command": launcher(cfg), "args": [], "env": {"F1_CONTEXT": context}}}}, indent=2) + "\n")


def add_tutor(cfg: Config) -> None:
    """Give the tutorial folder's own Claude Code, Codex, and Antigravity sessions the analyst tools (with context),
    so the learner can ask questions in the same chat from Lesson 4. Written by `bin/f1 setup` and again when the
    prefix changes. All files are local to the tutorial folder and go with it."""
    server = cfg.names.mcp_server
    (cfg.kit_dir / ".mcp.json").write_text(json.dumps({"mcpServers": {server: {
        "command": launcher(cfg), "args": [], "env": {"F1_CONTEXT": "on"}}}}, indent=2) + "\n")
    local = cfg.kit_dir / ".claude" / "settings.local.json"
    local.parent.mkdir(exist_ok=True)
    local.write_text(json.dumps({"enabledMcpjsonServers": [server],
                                 "permissions": {"allow": [f"mcp__{server}"]}}, indent=2) + "\n")
    codex = cfg.kit_dir / ".codex" / "config.toml"
    codex.parent.mkdir(exist_ok=True)
    codex.write_text(codex_project_config(cfg))
    _write_antigravity_plugin(cfg.kit_dir, cfg, "on")


def codex_project_config(cfg: Config, context: str = "on") -> str:
    """Codex settings for chats opened in the tutorial folder. Codex reads them only once the learner trusts the
    folder. Network access lets `bin/f1` reach the trials and downloads; the server gives the chat the analyst's
    tools, as `.mcp.json` does for Claude Code. json.dumps writes a valid TOML string for the path."""
    server = cfg.names.mcp_server
    return ("# Written by bin/f1 setup. Codex reads this once you trust the f1-tutorial folder.\n"
            "sandbox_mode = \"workspace-write\"\n\n"
            "[sandbox_workspace_write]\nnetwork_access = true\n\n"
            f"[mcp_servers.{server}]\ncommand = {json.dumps(launcher(cfg))}\nargs = []\n"
            "startup_timeout_sec = 60\ntool_timeout_sec = 180\n\n"
            f"[mcp_servers.{server}.env]\nF1_CONTEXT = \"{context}\"\n")


def folders(cfg: Config) -> dict[str, Path]:
    return {"on": cfg.kit_dir / "analyst", "off": cfg.kit_dir / "analyst-no-context"}


def add_claude(cfg: Config, st: State) -> list[str]:
    server = cfg.names.mcp_server
    lines = []
    for mode, folder in folders(cfg).items():
        (folder / ".claude").mkdir(parents=True, exist_ok=True)
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": {server: {
            "command": launcher(cfg), "args": [], "env": {"F1_CONTEXT": mode}}}}, indent=2) + "\n")
        (folder / ".claude" / "settings.json").write_text(json.dumps({
            "permissions": {"allow": [f"mcp__{server}"], "deny": ["Bash", "Edit", "Write"]}}, indent=2) + "\n")
        (folder / "CLAUDE.md").write_text(ANALYST_CLAUDE_MD.format(server=server))
        (folder / "AGENTS.md").write_text(ANALYST_CLAUDE_MD.format(server=server))
        (folder / ".codex").mkdir(exist_ok=True)
        (folder / ".codex" / "config.toml").write_text(codex_project_config(cfg, mode))
        _write_antigravity_plugin(folder, cfg, mode)
        st.record("dir", str(folder.resolve()), existed=False)
        lines.append(f"{folder.name}/: analyst tools {server} (context {mode})")
    st.save()
    return lines


def _block(cfg: Config) -> str:
    name = cfg.names.mcp_server
    return (f"# f1-tutorial: begin {name}\n[mcp_servers.{name}]\ncommand = \"{launcher(cfg)}\"\nargs = []\n"
            f"startup_timeout_sec = 60\ntool_timeout_sec = 180\n# f1-tutorial: end {name}\n")


def add_codex(cfg: Config, st: State, path: Path = CODEX_CONFIG) -> str:
    name = cfg.names.mcp_server
    existed = path.exists()
    text = path.read_text() if existed else ""
    if f"[mcp_servers.{name}]" in text and f"# f1-tutorial: begin {name}" not in text:
        raise F1Error(f"{path} already has an mcp_servers.{name} entry that the tutorial didn't write; not touching it")
    text = remove_block(text, name)
    if text and not text.endswith("\n"):
        text += "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + ("\n" if text else "") + _block(cfg))
    st.record("mcp", f"codex:{name}", existed=False, path=str(path), file_existed=existed)
    st.save()
    return f"Codex: added {name} to {path}"


def remove_block(text: str, name: str) -> str:
    begin, end = f"# f1-tutorial: begin {name}", f"# f1-tutorial: end {name}"
    if begin not in text:
        return text
    head, rest = text.split(begin, 1)
    tail = rest.split(end, 1)[1] if end in rest else ""
    return head.rstrip("\n") + ("\n" if head.strip() else "") + tail.lstrip("\n")


def remove_codex(item: dict) -> None:
    path = Path(item.get("path", str(CODEX_CONFIG)))
    if not path.exists():
        return
    name = item["id"].split(":", 1)[1]
    new = remove_block(path.read_text(), name)
    if not new.strip() and not item.get("file_existed", True):
        path.unlink()
    else:
        path.write_text(new)


# Lesson 4's experiment ----------------------------------------------------------------------------------------------

def experiment_start(cfg: Config) -> str:
    """Start a bounded comparison without logging the learner's question or answers."""
    folder = cfg.kit_dir / "logs"
    folder.mkdir(exist_ok=True)
    path = folder / "experiment-active.json"
    ident = uuid.uuid4().hex
    try:
        with path.open("x") as marker:
            marker.write(json.dumps({"id": ident, "started": time.time()}) + "\n")
    except FileExistsError:
        raise F1Error("an experiment is already active; stop it before starting another") from None
    return ident


def experiment_stop(cfg: Config) -> str:
    path = cfg.kit_dir / "logs" / "experiment-active.json"
    if not path.exists():
        raise F1Error("no experiment is active")
    try:
        ident = json.loads(path.read_text())["id"]
    except (KeyError, ValueError):
        raise F1Error("the experiment marker is damaged; inspect it before continuing") from None
    path.unlink()
    return ident


def tool_calls(cfg: Config, since_hours: float = 12, experiment_id: str | None = None) -> list[dict]:
    """Summarise server processes, or aggregate modes within a specifically marked experiment."""
    log = cfg.kit_dir / "logs" / "mcp-calls.jsonl"
    if not log.exists():
        return []
    cutoff = time.time() - since_hours * 3600
    by_pid: dict[object, dict] = {}
    for line in log.read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if (experiment_id is None and e.get("t", 0) < cutoff) or \
                (experiment_id is not None and e.get("experiment_id") != experiment_id):
            continue
        key = e["context"] if experiment_id is not None else e["pid"]
        s = by_pid.setdefault(key, {"context": e["context"], "first": e["t"], "calls": defaultdict(int),
                                    "failed": defaultdict(int), "unclassified": defaultdict(int)})
        s["calls"][e["tool"]] += 1
        if e.get("outcome") == "error":
            s["failed"][e["tool"]] += 1
        elif e.get("outcome") not in ("ok", "error"):
            s["unclassified"][e["tool"]] += 1
    return sorted(by_pid.values(), key=lambda s: s["first"], reverse=True)
