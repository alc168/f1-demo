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
from .errors import F1Error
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
        (free_gb >= 2, f"free disk space {free_gb:.2f} GB", "free up enough space to have at least 2 GB available"),
        (_in_kit(Path(sys.prefix), cfg), "Python runs from the tutorial folder (not the system one)",
         "ask your AI tutor to run: bin/f1 setup"),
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
        (uv_ok, "uv installed inside the tutorial folder", "ask your AI tutor to run: bin/f1 setup"),
        (sys.version_info[:2] == (3, 12) and _in_kit(Path(sys.prefix), cfg),
         f"Python {platform.python_version()} in the tutorial folder", "ask your AI tutor to run: bin/f1 setup"),
        (not missing, "Python packages installed" + (f" (missing: {', '.join(missing)})" if missing else ""),
         "ask your AI tutor to run: bin/f1 setup"),
        (True, f"settings read: prefix {cfg.prefix}", ""),
        (bool(peek), "asked OpenF1 a live question" + (f" ({peek['source']}: {peek['winner_name']} won)"
                                                         if peek else ""),
         "ask your AI tutor to run: bin/f1 peek"),
    ]


def check_1(cfg: Config, st: State) -> list[Check]:
    from . import snowflake as sf
    n = cfg.names
    paths = sf.key_paths(cfg)
    private = all(p.exists() and (p.stat().st_mode & 0o077) == 0 for p in paths.values())
    checks: list[Check] = [(private, "key pairs made; the private keys are readable only by you (~/.f1-tutorial)",
                            "bin/f1 snowflake rotate-keys (the keys were lost after setup)" if sf.keys_lost(cfg, st)
                            else "ask your AI tutor to run: bin/f1 keys")]
    try:
        checks.append((True, f"account identifier saved: {sf.account(cfg, st)}", ""))
    except F1Error as e:
        return checks + [(False, "account identifier saved", str(e))]

    def login(who: str, role: str, then=None) -> None:
        user = n.user_service if who == "svc" else n.user_agent
        try:
            con = sf.connect(cfg, st, who, role)
        except F1Error as e:
            checks.append((False, f"{user} signs in with its key (role {role})", str(e)))
            return
        try:
            checks.append((True, f"{user} signs in with its key (role {role})", ""))
            if then:
                then(con)
        finally:
            con.close()

    def warehouse(con) -> None:
        rows = sf.query(con, f"show warehouses like '{n.warehouse}'")
        w = rows[0] if rows else {}
        small = w.get("size") == "X-Small" and str(w.get("auto_suspend")) == "60"
        checks.append((small, f"warehouse {n.warehouse}: {w.get('size', 'missing')}, switches off after "
                              f"{w.get('auto_suspend', '?')} s", "run the setup SQL again"))

    def read_only(con) -> None:
        refused, msg = sf.try_write(con, cfg)
        checks.append((refused, f"{n.user_agent} is refused when it tries to create a table",
                       "the agent must be read-only: run the setup SQL again and ask for help"))

    login("svc", n.role_transformer, warehouse)
    login("svc", n.role_loader)
    login("agent", n.role_analyst, read_only)
    return checks


def check_2(cfg: Config, st: State) -> list[Check]:
    from . import fivetran
    saved = all(fivetran.credentials(cfg))
    checks: list[Check] = [(saved, "Fivetran API key saved in the Keychain",
                            "ask your AI tutor to run: bin/f1 secret fivetran_api_key (and fivetran_api_secret)")]
    if not saved:
        return checks
    try:
        api = fivetran.Api(cfg)
        gid = fivetran.group_id(st)
        dest = api.call("GET", f"/destinations/{gid}", ok404=True) or {}
        checks.append((dest.get("setup_status") == "connected" or dest.get("setup_status") == "CONNECTED",
                       f"Snowflake destination {dest.get('setup_status', 'missing')}", "run: bin/f1 fivetran setup"))
        found = {name: c for name, c in fivetran.status(cfg, st)}
        for w in fivetran.CONNECTORS:
            name = fivetran.schema_name(cfg, w)
            c = found.get(name, {})
            checks.append((bool(c.get("succeeded_at")), f"{name}: first sync finished"
                           + (f" ({c['succeeded_at'][:16]})" if c.get("succeeded_at") else ""),
                           "start the initial sync in Fivetran, then wait for it" if c else
                           "run: bin/f1 fivetran deploy"))
        counts = fivetran.table_counts(cfg, st)
        o, d = fivetran.schema_name(cfg, "openf1").upper(), fivetran.schema_name(cfg, "documents").upper()
        for table in (f"{o}.SESSION_RESULT", f"{o}.LAPS", f"{d}.TRANSCRIPT_PASSAGES"):
            checks.append((counts.get(table, 0) > 0, f"{table}: {counts.get(table, 0):,} rows in Snowflake",
                           "wait for the sync to finish"))
        row = fivetran.raw_winner(cfg, st)
        checks.append((bool(row and row.get("_FIVETRAN_SYNCED")), "rows carry _fivetran_synced (when Fivetran "
                       "loaded them)", "wait for the openf1 sync to finish"))
        if st.fact("fivetran_openf1_size") == "sample" and not st.fact("fivetran_widened_at"):
            checks.append((True, "race data is the SAMPLE: four 2025 races, loaded from the saved copy "
                           "(the rest of the season can follow with bin/f1 fivetran widen, once OpenF1 is open)", ""))
    except F1Error as e:
        checks.append((False, "Fivetran and Snowflake reachable", str(e)))
    return checks


def _safely(checks: list[Check], what: str, fn) -> None:
    try:
        fn()
    except F1Error as e:
        checks.append((False, what, str(e)))
    except Exception as e:  # a missing table is a normal "not yet" here
        checks.append((False, what, str(e).strip().splitlines()[0][:160] if str(e).strip() else type(e).__name__))


def check_3(cfg: Config, st: State) -> list[Check]:
    from . import context
    checks: list[Check] = []
    if "dbt_job" in {i.get("type") for i in st.installed if i["kind"] == "dbt"}:
        from . import dbt_platform

        def job():
            run = dbt_platform.last_run(cfg, st)
            checks.append((bool(run and run.get("is_success")), "dbt job: last run "
                           + (run.get("status_humanized", "?") if run else "not run yet"),
                           "start the job in dbt (Run now) and wait for it"))
        _safely(checks, "dbt platform reachable", job)

    def agents():
        counts = context.context_counts(cfg, st)
        for t in context.AGENT_TABLES:
            checks.append((counts.get(t, 0) >= context.MINIMUM[t], f"AGENTS.{t}: {counts.get(t, 0)} rows "
                           "(the agent can read it)", "run the dbt job again"))
    _safely(checks, "the agent can read the AGENTS context", agents)

    def winner():
        row = context.named_winner(cfg, st)
        checks.append((bool(row), "the Singapore winner has a name now" + (f": {row['FULL_NAME']}" if row else ""),
                       "run the dbt job again"))
    _safely(checks, "the agent can read the F1 tables", winner)
    return checks


def check_4(cfg: Config, st: State) -> list[Check]:
    from . import mcp_setup, snowflake as sf
    checks: list[Check] = []
    f = mcp_setup.folders(cfg)
    checks.append(((cfg.kit_dir / ".mcp.json").exists(), "this tutorial folder's chats have the analyst's tools",
                   "ask your AI tutor to run: bin/f1 setup"))
    checks.append(((f["off"] / ".mcp.json").exists(), "the no-context folder is set up for the experiment",
                   "ask your AI tutor to run: bin/f1 mcp add claude"))
    calls = mcp_setup.tool_calls(cfg, since_hours=24 * 30)
    on = [c for c in calls if c["context"] and c["calls"].get("run_sql")]
    off = [c for c in calls if not c["context"] and c["calls"].get("run_sql")]
    checks.append((bool(on), "asked the analyst a question with the context", "ask a question in this chat"))
    checks.append((bool(off), "used the analyst without context",
                   "ask it in a chat opened in the analyst-no-context folder"))
    compared = bool(st.data.get("answers", {}).get("4", {}).get("comparison"))
    checks.append((compared, "compared the same question and noted the results",
                   "compare both answers and record the comparison with bin/f1 answer 4 comparison"))

    def season():
        con = sf.connect(cfg, st, "agent")
        try:
            n = sf.query(con, f"select count(distinct session_key) as n from {cfg.names.database}.F1.session_result")
        finally:
            con.close()
        races = int(n[0]["N"]) if n else 0
        checks.append((races >= 20, f"full season in the F1 tables: {races} races",
                       "the season is still loading or dbt hasn't run since; run the dbt job again later"))
    _safely(checks, "the F1 tables are readable", season)
    return checks


def check_5(cfg: Config, st: State) -> list[Check]:
    from . import embed, ollama, search, snowflake as sf
    checks: list[Check] = [(ollama.running(), "Ollama is running", "ask your AI tutor to run: bin/f1 ollama start")]
    if not checks[0][0]:
        return checks
    checks.append((ollama.has_model(), f"{embed.MODEL} model on this Mac", "ask your AI tutor to run: bin/f1 ollama pull"))

    def vectors():
        con = sf.connect(cfg, st, "svc")
        try:
            left = sum(len(v) for v in embed.todo(con, cfg.names.database).values())
            have = sum(embed.counts(con, cfg.names.database).values())
        finally:
            con.close()
        checks.append((have > 0 and left == 0, f"{have:,} passages embedded, {left:,} still to do",
                       "ask your AI tutor to run: bin/f1 embed"))
        con = sf.connect(cfg, st, "agent")
        try:
            rows = search.search(con, "limit on how much rubber a team can use", cfg.names.database)
        finally:
            con.close()
        checks.append((bool(rows and rows[0].get("source_url")), "search returns passages with a source_url",
                       "ask your AI tutor to run: bin/f1 embed"))
    _safely(checks, "embeddings in Snowflake", vectors)
    return checks


def check_6(cfg: Config, st: State) -> list[Check]:
    from . import mcp_setup
    text = mcp_setup.CODEX_CONFIG.read_text() if mcp_setup.CODEX_CONFIG.exists() else ""
    answers = st.data["answers"].get("6", {})
    codex = f"[mcp_servers.{cfg.names.mcp_server}]" in text
    other = (mcp_setup.folders(cfg)["on"] / ".mcp.json").exists()
    return [
        (codex or other, "second-agent tool configuration exists" + (" (Codex)" if codex else
                                                                     " (analyst folder)" if other else ""),
         "ask your AI tutor to run: bin/f1 mcp add codex, or bin/f1 mcp add claude"),
        (bool(answers.get("second")), "recorded a comparison with the second agent",
         "ask the answer card's questions in the second agent"),
        (bool(answers.get("teachback")), "explained the whole pipeline back", "do the teach-back"),
    ]


CHECKS: dict[int, Callable[[Config, State], list[Check]]] = {0: check_0, 1: check_1, 2: check_2, 3: check_3,
                                                             4: check_4, 5: check_5, 6: check_6}


def show(checks: list[Check]) -> bool:
    for passed, what, hint in checks:
        ui.ok(what) if passed else ui.bad(what, hint)
    return all(c[0] for c in checks)
