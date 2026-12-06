"""Lesson 1: key pairs, the setup and teardown SQL, and key-pair logins to Snowflake.

The learner runs the SQL as an admin in Snowsight. After that, scripts sign in with key pairs: local copies stay
in ~/.f1-tutorial (mode 600) and never pass through the AI, the chat or a web page.
"""
from __future__ import annotations

import base64
import os
import re
import subprocess
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from .config import KEYS_DIR, Config
from .errors import F1Error
from .state import State

ACCOUNT_RE = re.compile(r"^[A-Z][A-Z0-9]*-[A-Z0-9_]+$")
TEST_TABLE = "F1_TUTORIAL_WRITE_TEST"


# keys ------------------------------------------------------------------------------------------------------------

def key_paths(cfg: Config, keys_dir: Path = KEYS_DIR) -> dict[str, Path]:
    p = cfg.prefix.lower()
    return {
        "svc": keys_dir / f"{p}_svc.p8",                # PKCS8: Fivetran and Python
        "svc_pkcs1": keys_dir / f"{p}_svc_pkcs1.pem",   # PKCS1: dbt platform
        "agent": keys_dir / f"{p}_agent.p8",            # PKCS8: the read-only agent
    }


def _write_private(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def make_keys(cfg: Config, st: State, keys_dir: Path = KEYS_DIR) -> list[str]:
    """Create the key pairs once. Returns a line per key file (created or kept). Never prints key material."""
    paths = key_paths(cfg, keys_dir)
    dir_existed = keys_dir.exists()
    keys_dir.mkdir(mode=0o700, exist_ok=True)
    os.chmod(keys_dir, 0o700)
    st.record("dir", str(keys_dir), existed=dir_existed)
    lines = []
    for who in ("svc", "agent"):
        path = paths[who]
        if path.exists():
            lines.append(f"kept {path}")
        else:
            key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            _write_private(path, key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                   serialization.NoEncryption()))
            st.record("file", str(path), existed=False)
            lines.append(f"created {path}")
    pk1 = paths["svc_pkcs1"]
    if not pk1.exists():
        key = _load_private(paths["svc"])
        _write_private(pk1, key.private_bytes(serialization.Encoding.PEM,
                                              serialization.PrivateFormat.TraditionalOpenSSL,
                                              serialization.NoEncryption()))
        st.record("file", str(pk1), existed=False)
        lines.append(f"created {pk1} (the same key in the format dbt wants)")
    return lines


def _load_private(path: Path):
    try:
        return serialization.load_pem_private_key(path.read_bytes(), password=None)
    except FileNotFoundError:
        raise F1Error(f"missing key file {path}. If Snowflake setup was already done, these keys can't be "
                      "recovered: restore the folder from a backup, or make new ones with bin/f1 snowflake "
                      "rotate-keys (running bin/f1 keys alone would break the Snowflake logins). On a fresh "
                      "start, run bin/f1 keys") from None


def public_key_body(path: Path) -> str:
    """The public half, as the one-line base64 text Snowflake expects. Public keys are not secret."""
    der = _load_private(path).public_key().public_bytes(serialization.Encoding.DER,
                                                         serialization.PublicFormat.SubjectPublicKeyInfo)
    return base64.b64encode(der).decode()


def keys_lost(cfg: Config, st: State, keys_dir: Path = KEYS_DIR) -> list[Path]:
    """Key files this tutorial made earlier (it recorded them) that are no longer on this Mac."""
    wanted = {str(p) for p in key_paths(cfg, keys_dir).values()}
    made = [Path(i["id"]) for i in st.installed
            if i["kind"] == "file" and i["id"] in wanted and not i.get("existed")]
    return [p for p in made if not p.exists()]


def rotate_keys(cfg: Config, st: State, replace: bool = False, keys_dir: Path = KEYS_DIR) -> list[str]:
    """Make new key pairs after the old private keys were lost (or on request). Existing key files are only
    touched with replace=True, and are kept next to the new ones as *.replaced-<time>, never deleted.
    The new public keys reach Snowflake only when the learner runs the new setup SQL."""
    paths = key_paths(cfg, keys_dir)
    present = [p for p in paths.values() if p.exists()]
    lines = []
    if present:
        if not replace:
            raise F1Error("key files already exist (" + ", ".join(p.name for p in present) + "). If they are "
                          "the lost-keys case you are not in, leave them; to replace them on purpose, run "
                          "bin/f1 snowflake rotate-keys --replace (the old ones are kept as *.replaced-<time>)")
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        for p in present:
            kept = p.with_name(f"{p.name}.replaced-{stamp}")
            p.rename(kept)
            os.chmod(kept, 0o600)
            st.record("file", str(kept), existed=False)
            lines.append(f"kept the old key as {kept}")
        for p in paths.values():          # forget the moved originals; make_keys records the new files
            st.forget("file", str(p))
    return lines + make_keys(cfg, st, keys_dir)


# SQL -------------------------------------------------------------------------------------------------------------

def ready_dir(cfg: Config) -> Path:
    d = cfg.kit_dir / "sql" / "ready"
    d.mkdir(parents=True, exist_ok=True)
    return d


def objects(cfg: Config) -> list[tuple[str, str]]:
    """(type, name) of everything setup.sql creates, in the order teardown drops them (users last)."""
    n = cfg.names
    return [("database", n.database), ("warehouse", n.warehouse), ("role", n.role_analyst),
            ("role", n.role_transformer), ("role", n.role_loader), ("user", n.user_agent), ("user", n.user_service)]


def render_setup(cfg: Config, keys_dir: Path = KEYS_DIR) -> str:
    paths = key_paths(cfg, keys_dir)
    text = (cfg.kit_dir / "sql" / "setup.sql").read_text()
    text = (text.replace("{{SVC_PUBLIC_KEY}}", public_key_body(paths["svc"]))
                .replace("{{AGENT_PUBLIC_KEY}}", public_key_body(paths["agent"]))
                .replace("{{P}}", cfg.prefix))
    if "{{" in text:
        raise F1Error("setup.sql has an unfilled placeholder")
    return text


def write_setup(cfg: Config, st: State, keys_dir: Path = KEYS_DIR) -> Path:
    """Write the ready-to-run setup SQL and record the objects it creates (so removal knows about them even if the
    learner stops before Lesson 1's check)."""
    path = ready_dir(cfg) / f"setup_{cfg.prefix}.sql"
    path.write_text(render_setup(cfg, keys_dir))
    for kind, name in objects(cfg):
        st.record("snowflake", name, existed=False, type=kind)
    return path


def render_teardown(cfg: Config, items: list[dict]) -> str:
    order = {name: i for i, (_, name) in enumerate(objects(cfg))}
    drops = []
    for item in sorted(items, key=lambda i: order.get(i["id"], -1)):
        kind, name = item.get("type", ""), item["id"]
        if kind not in ("database", "warehouse", "role", "user") or not name.startswith(cfg.prefix + "_"):
            raise F1Error(f"refusing to drop {kind} {name}: not a {cfg.prefix}_ object the tutorial made")
        drops.append(f"drop {kind} if exists {name};")
    text = (cfg.kit_dir / "sql" / "teardown.sql").read_text()
    return text.replace("{{DROPS}}", "\n".join(drops)).replace("{{P}}", cfg.prefix)


def write_teardown(cfg: Config, items: list[dict]) -> Path:
    path = ready_dir(cfg) / f"teardown_{cfg.prefix}.sql"
    path.write_text(render_teardown(cfg, items))
    return path


def copy_to_clipboard(item: Path | str) -> None:
    """Copy a file's contents (a Path) or a text (a str) to the clipboard."""
    data = item.read_bytes() if isinstance(item, Path) else item.encode()
    subprocess.run(["/usr/bin/pbcopy"], input=data, check=True)


# account ---------------------------------------------------------------------------------------------------------

def normalise_account(value: str) -> str:
    v = value.strip().upper()
    v = re.sub(r"^HTTPS?://", "", v)
    v = v.split("/")[0].removesuffix(".SNOWFLAKECOMPUTING.COM").replace(".", "-")
    if not ACCOUNT_RE.match(v):
        raise F1Error(f"'{value}' doesn't look like a Snowflake account identifier (like ABCDEFG-XY12345)")
    return v


def account(cfg: Config, st: State) -> str:
    acct = cfg.snowflake_account or st.fact("snowflake_account") or ""
    if not acct:
        raise F1Error("the Snowflake account identifier isn't saved yet; ask your AI tutor to run: "
                      "bin/f1 snowflake account ORG-ACCOUNT")
    return normalise_account(acct)


# logins ----------------------------------------------------------------------------------------------------------

def connect(cfg: Config, st: State, who: str, role: str | None = None, keys_dir: Path = KEYS_DIR):
    """Sign in as the service user ("svc") or the agent ("agent") with its private key."""
    import logging
    import warnings

    import snowflake.connector
    logging.getLogger("snowflake.connector").setLevel(logging.ERROR)
    warnings.filterwarnings("ignore", category=FutureWarning, module=r"snowflake\.")
    n = cfg.names
    user = {"svc": n.user_service, "agent": n.user_agent}[who]
    role = role or {"svc": n.role_transformer, "agent": n.role_analyst}[who]
    der = _load_private(key_paths(cfg, keys_dir)[who]).private_bytes(
        serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    try:
        return snowflake.connector.connect(account=account(cfg, st), user=user, role=role, private_key=der,
                                           warehouse=n.warehouse, database=n.database, login_timeout=30,
                                           network_timeout=60)
    except F1Error:
        raise
    except Exception as e:
        raise F1Error(explain(e, user)) from None


def explain(e: Exception, user: str) -> str:
    msg = str(e)
    if "JWT token is invalid" in msg or "Incorrect username" in msg:
        return f"Snowflake didn't accept the key for {user}: the setup SQL hasn't run yet, or ran with older keys"
    if "Role" in msg and "not granted" in msg:
        return f"{user} doesn't have that role; run the setup SQL again"
    if "404" in msg or "403" in msg or "account" in msg.lower() and "verify" in msg.lower():
        return "Snowflake couldn't find that account; check the account identifier"
    first = msg.strip().splitlines()[0] if msg.strip() else type(e).__name__
    return f"Snowflake login failed: {first[:200]}"


def is_gone(cfg: Config, st: State, keys_dir: Path = KEYS_DIR) -> bool:
    """True when the service user can no longer sign in, which teardown drops last."""
    try:
        connect(cfg, st, "svc", keys_dir=keys_dir).close()
        return False
    except F1Error as e:
        if "didn't accept the key" in str(e):
            return True
        raise


def query(con, sql: str) -> list[dict]:
    from snowflake.connector import DictCursor
    with con.cursor(DictCursor) as cur:
        cur.execute(sql)
        return cur.fetchall()


def try_write(con, cfg: Config) -> tuple[bool, str]:
    """Ask the agent's connection to create a table. Returns (refused, Snowflake's message)."""
    table = f"{cfg.names.database}.PUBLIC.{TEST_TABLE}"
    try:
        with con.cursor() as cur:
            cur.execute(f"create table {table} (a int)")
            cur.execute(f"drop table if exists {table}")
        return False, "the table was created (and dropped again): this user is NOT read-only"
    except Exception as e:
        return True, str(e).strip().splitlines()[-1][:200]
