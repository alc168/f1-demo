"""Lesson 2: Fivetran by REST API and the Connector SDK.

The API key and secret come from the Keychain (entered by the learner in a native dialog). The Snowflake private key
is read from ~/.f1-tutorial and sent straight to Fivetran's API: it never passes through the AI or a web page.
Only objects named with the prefix are created, and only recorded ones are deleted.
"""
from __future__ import annotations

import base64
import os
import subprocess

import requests

from . import secrets
from . import snowflake as sf
from .config import Config
from .errors import F1Error
from .state import State

API = "https://api.fivetran.com/v1"
CONNECTORS = ("openf1", "documents")
MAX_OTHER_CONNECTIONS = 25   # more than this and it looks like a company account, not a personal trial


def split_combined(value: str | None) -> tuple[str, str] | None:
    """Fivetran's deploy tool uses one value: base64 of "key:secret". Accept that in the key box too."""
    if not value or len(value) < 24:
        return None
    try:
        text = base64.b64decode(value, validate=True).decode("ascii")
    except (ValueError, UnicodeDecodeError):
        return None
    key, sep, secret = text.partition(":")
    return (key, secret) if sep and key and secret else None


def credentials(cfg: Config) -> tuple[str | None, str | None]:
    key = secrets.read(cfg.names, "fivetran_api_key")
    combined = split_combined(key)
    if combined:
        return combined
    return key, secrets.read(cfg.names, "fivetran_api_secret")


class Api:
    def __init__(self, cfg: Config):
        key, secret = credentials(cfg)
        if not key or not secret:
            raise F1Error("the Fivetran key or secret is missing, or the combined value wasn't recognised. "
                          "Copy the separate key and secret into bin/f1 secret fivetran_api_key and "
                          "bin/f1 secret fivetran_api_secret")
        self._auth = (key, secret)
        self.deploy_key = base64.b64encode(f"{key}:{secret}".encode()).decode()

    def call(self, method: str, path: str, ok404: bool = False, **kw) -> dict | None:
        try:
            r = requests.request(method, API + path, auth=self._auth, timeout=90,
                                 headers={"Accept": "application/json;version=2", "User-Agent": "f1-tutorial"}, **kw)
        except requests.RequestException as e:
            raise F1Error(f"couldn't reach Fivetran: {type(e).__name__}") from None
        if r.status_code == 404 and ok404:
            return None
        if r.status_code == 401:
            raise F1Error("Fivetran didn't accept the API key; make a new key and save it again with bin/f1 secret")
        if r.status_code >= 400:
            try:
                msg = r.json().get("message", "")
            except ValueError:
                msg = r.text[:200]
            raise F1Error(f"Fivetran said {r.status_code}: {msg}")
        return r.json().get("data", {}) if r.content else {}

    def items(self, path: str) -> list[dict]:
        out, cursor = [], None
        while True:
            data = self.call("GET", path, params={"limit": 1000, **({"cursor": cursor} if cursor else {})})
            out += data.get("items", [])
            cursor = data.get("next_cursor")
            if not cursor:
                return out


# helpers ---------------------------------------------------------------------------------------------------------

def schema_name(cfg: Config, which: str) -> str:
    return {"openf1": cfg.names.connection_openf1, "documents": cfg.names.connection_documents}[which]


def recorded(st: State, kind: str) -> list[dict]:
    return [i for i in st.installed if i["kind"] == "fivetran" and i.get("type") == kind]


def group_id(st: State) -> str:
    g = recorded(st, "group")
    if not g:
        raise F1Error("the Fivetran destination isn't set up yet; ask your AI tutor to run: bin/f1 fivetran setup")
    return g[0]["id"].split(":", 1)[1]


def account_connections(api: Api, groups: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    """List connections by destination: the account-wide endpoint may not include them all."""
    groups = api.items("/groups") if groups is None else groups
    result = []
    for group in groups:
        gid = group.get("id")
        if not gid:
            raise F1Error("Fivetran returned a destination without an id; cannot safely inspect its connections")
        result.extend(api.items(f"/groups/{gid}/connections"))
    return groups, result


def guard_account(api: Api, cfg: Config, connections: list[dict] | None = None) -> str:
    """Refuse accounts that look like a company account rather than the learner's own trial."""
    info = api.call("GET", "/account/info")
    if connections is None:
        _, connections = account_connections(api)
    others = [c for c in connections
              if not str(c.get("schema", "")).startswith(cfg.prefix.lower() + "_")]
    if len(others) > MAX_OTHER_CONNECTIONS:
        raise F1Error(f"this Fivetran account already has {len(others)} connections, so it looks like a company "
                      "account. The tutorial only runs in your own trial: sign up with a personal email.")
    return info.get("account_name", "?")


# destination -----------------------------------------------------------------------------------------------------

def setup(cfg: Config, st: State, reuse_existing: bool = False) -> list[str]:
    api = Api(cfg)
    account = guard_account(api, cfg)
    n = cfg.names
    lines = [f"Fivetran account: {account}"]
    group = next((g for g in api.items("/groups") if g.get("name") == n.fivetran_group), None)
    if group is not None and not any(i["id"] == f"group:{group['id']}" for i in recorded(st, "group")) \
            and not reuse_existing:
        raise F1Error(f"destination group {n.fivetran_group} already exists but isn't recorded by this tutorial; "
                      "choose a new prefix, or explicitly choose to reuse it with --reuse-existing")
    if group is None:
        group = api.call("POST", "/groups", json={"name": n.fivetran_group})
        st.record("fivetran", f"group:{group['id']}", existed=False, type="group", name=n.fivetran_group)
        lines.append(f"created destination group {n.fivetran_group}")
    else:
        st.record("fivetran", f"group:{group['id']}", existed=not recorded(st, "group"), type="group",
                  name=n.fivetran_group)
        lines.append(f"found destination group {n.fivetran_group}")
    st.save()
    gid = group["id"]
    dest = api.call("GET", f"/destinations/{gid}", ok404=True)
    if dest is None:
        pem = sf.key_paths(cfg)["svc"].read_text()
        dest = api.call("POST", "/destinations", json={
            "group_id": gid, "service": "snowflake", "time_zone_offset": "0", "run_setup_tests": True,
            "trust_certificates": True, "trust_fingerprints": True,
            "config": {"host": f"{sf.account(cfg, st).lower()}.snowflakecomputing.com", "port": 443,
                       "database": n.database, "auth": "KEY_PAIR", "user": n.user_service, "private_key": pem,
                       "is_private_key_encrypted": False, "role": n.role_loader}})
        st.record("fivetran", f"destination:{gid}", existed=False, type="destination", name=n.fivetran_group)
        lines.append(f"created the Snowflake destination ({n.database}, user {n.user_service}, role {n.role_loader})")
    else:
        st.record("fivetran", f"destination:{gid}", existed=not recorded(st, "destination"), type="destination",
                  name=n.fivetran_group)
        dest = api.call("POST", f"/destinations/{gid}/test", json={}) or dest
        lines.append("found the Snowflake destination and tested it again")
    st.save()
    for t in dest.get("setup_tests", []):
        lines.append(f"  setup test {t.get('title')}: {t.get('status')}")
    lines.append(f"destination status: {dest.get('setup_status', '?')}")
    return lines


def update_destination_key(cfg: Config, st: State) -> list[str]:
    """After the Snowflake keys were rotated: send the service user's current private key to the Fivetran
    destination and run its setup tests. Only the key changes."""
    api = Api(cfg)
    gid = group_id(st)
    pem = sf.key_paths(cfg)["svc"].read_text()
    dest = api.call("PATCH", f"/destinations/{gid}", json={
        "run_setup_tests": True, "trust_certificates": True, "trust_fingerprints": True,
        "config": {"auth": "KEY_PAIR", "private_key": pem, "is_private_key_encrypted": False}}) or {}
    lines = [f"  setup test {t.get('title')}: {t.get('status')}" for t in dest.get("setup_tests", [])]
    status = dest.get("setup_status", "?")
    if status != "connected":
        raise F1Error(f"Fivetran took the new key but the destination isn't connected (status {status}). "
                      "Check that the new setup SQL ran completely in Snowsight (Run All), then try again")
    return [f"Fivetran destination {cfg.names.fivetran_group} now uses the new service key (status {status})"] + lines


# connectors ------------------------------------------------------------------------------------------------------

def connections(api: Api, gid: str) -> dict[str, dict]:
    return {c.get("schema"): c for c in api.items(f"/groups/{gid}/connections")}


def configuration_name(which: str, size: str) -> str:
    """The configuration file to deploy. "sample" is the race connector reading its bundled saved copy of four
    races (no OpenF1 needed); the documents connector has no such thing, so it takes its small configuration."""
    return "small" if size == "sample" and which != "openf1" else size


def require_openf1_open(size: str) -> None:
    """OpenF1 locks its free API during live F1 sessions (HTTP 401). Say so now, and give the learner the choice,
    instead of uploading a connector whose first sync is certain to fail."""
    from . import openf1
    why = openf1.probe()
    if not why:
        return
    if size == "full":
        raise F1Error(
            f"{why}. The rest of the season can only be loaded while OpenF1 is open: the saved copy covers the "
            "four sample races only. Nothing was changed, and what is already loaded stays. Try again after the "
            "live session ends.")
    raise F1Error(
        f"{why}. Ask the learner which they prefer: (1) load the SAMPLE data now: the four 2025 races, from a saved "
        "copy that ships with the tutorial; the rest of the season follows later, once OpenF1 is open "
        "(bin/f1 fivetran deploy --sample, then later bin/f1 fivetran widen); or (2) wait until the live session "
        "ends, then run this again. Nothing was uploaded.")


def deploy(cfg: Config, st: State, size: str = "small", which: tuple[str, ...] = CONNECTORS,
           preflight: bool = True) -> list[str]:
    """Upload the connector code with `fivetran deploy`. New connections start paused: the learner starts the
    first sync in Fivetran (that starts the trial clock).

    size is "small" (four races), "sample" (the same four races from the saved copy, for when OpenF1 is locked) or
    "full" (the whole season). Small and full need OpenF1 to be open, and say so before uploading if it isn't."""
    if preflight and "openf1" in which and size != "sample":
        require_openf1_open(size)
    api = Api(cfg)
    gid = group_id(st)
    fivetran_cli = cfg.kit_dir / ".venv" / "bin" / "fivetran"
    lines = []
    for w in which:
        name = schema_name(cfg, w)
        before = connections(api, gid).get(name)
        folder = cfg.kit_dir / "connectors" / w
        env = {**os.environ, "PATH": f"{fivetran_cli.parent}{os.pathsep}{os.environ.get('PATH', '')}",
               "FIVETRAN_API_KEY": api.deploy_key, "FIVETRAN_DESTINATION_NAME": cfg.names.fivetran_group,
               "FIVETRAN_CONNECTION_NAME": name}
        r = subprocess.run([str(fivetran_cli), "deploy", "--configuration",
                            f"configuration.{configuration_name(w, size)}.json",
                            "--python-version", "3.12", "--yes"], cwd=folder, env=env, capture_output=True, text=True)
        out = (r.stdout + r.stderr).replace(api.deploy_key[:8], "********")
        if r.returncode != 0:
            last = [l for l in out.splitlines() if l.strip()][-3:]
            raise F1Error(f"deploying {name} failed: " + " / ".join(last)[:400])
        conn = connections(api, gid).get(name)
        if conn is None:
            raise F1Error(f"deployed {name}, but Fivetran doesn't list it; run bin/f1 fivetran status")
        st.record("fivetran", f"connection:{conn['id']}", existed=before is not None and not
                  any(i["id"] == f"connection:{conn['id']}" for i in st.installed), type="connection", name=name)
        st.set_fact(f"fivetran_{w}_size", configuration_name(w, size))
        st.save()
        what = "sample configuration: saved copy of four races" if configuration_name(w, size) == "sample" \
            else f"{configuration_name(w, size)} configuration"
        lines.append(f"{'updated' if before else 'created'} connection {name} ({what}), "
                     f"{'paused' if conn.get('paused') else 'running'}")
    return lines


def start(cfg: Config, st: State) -> list[str]:
    """Start a sync of each tutorial connection (the first one, or the next one after widen). Only in autonomous mode, after the learner agreed up
    front (bin/f1 consent): otherwise starting a sync is the learner's click, because it starts the trial clock."""
    if not st.fact("autonomous_consent"):
        raise F1Error("starting the syncs is the learner's click: they open each connection and click Start "
                      "initial sync (in autonomous mode, after they agree up front, the tutor may: bin/f1 consent)")
    api = Api(cfg)
    lines = []
    for item in recorded(st, "connection"):
        cid = item["id"].split(":", 1)[1]
        c = api.call("GET", f"/connections/{cid}", ok404=True)
        if c is None:
            lines.append(f"{item['name']}: not found")
            continue
        if c.get("paused"):
            api.call("PATCH", f"/connections/{cid}", json={"paused": False})
        if c.get("status", {}).get("sync_state") == "syncing":
            lines.append(f"{item['name']}: already syncing")
            continue
        api.call("POST", f"/connections/{cid}/sync", json={})     # first sync, or the next one after widen
        lines.append(f"{item['name']}: started")
    return lines


def status(cfg: Config, st: State) -> list[tuple[str, dict]]:
    api = Api(cfg)
    out = []
    for item in recorded(st, "connection"):
        c = api.call("GET", f"/connections/{item['id'].split(':', 1)[1]}", ok404=True)
        out.append((item["name"], c or {}))
    return out


def describe_status(c: dict) -> str:
    if not c:
        return "not found"
    s = c.get("status", {})
    state = "paused" if c.get("paused") else s.get("sync_state", "?")
    done = c.get("succeeded_at")
    return f"{state}; setup {s.get('setup_state', '?')}; last success {done or 'not yet'}" + \
        (f"; last failure {c['failed_at']}" if c.get("failed_at") and (not done or c["failed_at"] > done) else "")


def connection_url(c: dict) -> str:
    return f"https://fivetran.com/dashboard/connections/{c.get('id')}/status" if c.get("id") else ""


# removal ---------------------------------------------------------------------------------------------------------

def delete(cfg: Config, item: dict) -> None:
    kind, ident = item["id"].split(":", 1)
    api = Api(cfg)
    if kind == "connection":
        c = api.call("GET", f"/connections/{ident}", ok404=True)
        if c is None:
            return
        if not str(c.get("schema", "")).startswith(cfg.prefix.lower() + "_"):
            raise F1Error(f"refusing to delete connection {c.get('schema')}: not a {cfg.prefix} tutorial connection")
        api.call("DELETE", f"/connections/{ident}")
    elif kind in ("destination", "group"):
        g = api.call("GET", f"/groups/{ident}", ok404=True)
        if g is None:
            return
        if g.get("name") != cfg.names.fivetran_group:
            raise F1Error(f"refusing to delete group {g.get('name')}: not the tutorial's {cfg.names.fivetran_group}")
        if kind == "destination":
            api.call("DELETE", f"/destinations/{ident}", ok404=True)
        else:
            left = api.items(f"/groups/{ident}/connections")
            if left:
                raise F1Error(f"group {g.get('name')} still has {len(left)} connections; not deleting it")
            api.call("DELETE", f"/groups/{ident}")
    else:
        raise F1Error(f"unknown Fivetran item {item['id']}")


# raw data (the Lesson 2 win) ----------------------------------------------------------------------------------------

def raw_winner(cfg: Config, st: State, country: str = "Singapore") -> dict | None:
    db, schema = cfg.names.database, schema_name(cfg, "openf1").upper()
    con = sf.connect(cfg, st, "svc", cfg.names.role_loader)
    try:
        rows = _q(con, db, schema, country)
    finally:
        con.close()
    return rows[0] if rows else None


def _q(con, db: str, schema: str, country: str) -> list[dict]:
    from snowflake.connector import DictCursor
    with con.cursor(DictCursor) as cur:
        cur.execute(f"""
            select m.meeting_name, s.session_name, s.date_start, r.position, r.driver_number, r._fivetran_synced
            from {db}.{schema}.session_result r
            join {db}.{schema}.sessions s on s.session_key = r.session_key
            join {db}.{schema}.meetings m on m.meeting_key = s.meeting_key
            where m.country_name = %s and m.year = 2025 and s.session_name = 'Race' and r.position = 1""",
                    (country,))
        return cur.fetchall()


def table_counts(cfg: Config, st: State) -> dict[str, int]:
    """Row counts per raw table, from Snowflake's information schema (cheap: no table scans)."""
    db = cfg.names.database
    con = sf.connect(cfg, st, "svc", cfg.names.role_loader)
    try:
        rows = sf.query(con, f"""
            select table_schema, table_name, row_count from {db}.information_schema.tables
            where table_schema in ('{schema_name(cfg, "openf1").upper()}', '{schema_name(cfg, "documents").upper()}')
              and table_type = 'BASE TABLE'""")
    finally:
        con.close()
    return {f"{r['TABLE_SCHEMA']}.{r['TABLE_NAME']}": int(r["ROW_COUNT"] or 0) for r in rows}

