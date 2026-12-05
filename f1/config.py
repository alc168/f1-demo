"""Reads tutorial.toml. Every cloud object name comes from the prefix, so removal can never touch anything else."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .errors import F1Error

KIT_DIR = Path(__file__).resolve().parent.parent
KEYS_DIR = Path.home() / ".f1-tutorial"          # private keys only (mode 600), never inside the kit
PREFIX_RE = re.compile(r"^[A-Z][A-Z0-9]{1,9}$")
RESERVED_PREFIXES = {"F1", "PC", "SNOWFLAKE", "SYSTEM"}  # F1_* is the live demo; PC_* is Partner Connect


@dataclass(frozen=True)
class Names:
    """All names the tutorial creates. Built from the prefix only."""
    prefix: str

    @property
    def database(self) -> str: return f"{self.prefix}_DEMO"
    @property
    def warehouse(self) -> str: return f"{self.prefix}_WH"
    @property
    def role_loader(self) -> str: return f"{self.prefix}_LOADER"
    @property
    def role_transformer(self) -> str: return f"{self.prefix}_TRANSFORMER"
    @property
    def role_analyst(self) -> str: return f"{self.prefix}_ANALYST"
    @property
    def user_service(self) -> str: return f"{self.prefix}_SVC"
    @property
    def user_agent(self) -> str: return f"{self.prefix}_AGENT"
    @property
    def fivetran_group(self) -> str: return f"{self.prefix}_DEMO"
    @property
    def connection_openf1(self) -> str: return f"{self.prefix.lower()}_openf1"
    @property
    def connection_documents(self) -> str: return f"{self.prefix.lower()}_documents"
    @property
    def mcp_server(self) -> str: return f"{self.prefix.lower()}-analyst"
    @property
    def keychain_service(self) -> str: return "f1-tutorial"

    def keychain_account(self, secret: str) -> str:
        return f"{self.prefix}.{secret}"

    def all_cloud_names(self) -> list[str]:
        return [self.database, self.warehouse, self.role_loader, self.role_transformer, self.role_analyst,
                self.user_service, self.user_agent, self.fivetran_group, self.connection_openf1,
                self.connection_documents]


@dataclass(frozen=True)
class Config:
    kit_dir: Path
    prefix: str
    snowflake_account: str
    snowflake_region: str

    @property
    def names(self) -> Names:
        return Names(self.prefix)

    @property
    def state_path(self) -> Path:
        return self.kit_dir / "state.json"


def check_prefix(prefix: str) -> str:
    if not PREFIX_RE.match(prefix):
        raise F1Error(f"prefix '{prefix}' must be 2 to 10 capital letters or digits, starting with a letter")
    if prefix in RESERVED_PREFIXES:
        raise F1Error(f"prefix '{prefix}' is reserved (it would clash with existing objects); use F1T")
    return prefix


def load(kit_dir: Path = KIT_DIR) -> Config:
    path = kit_dir / "tutorial.toml"
    try:
        data = tomllib.loads(path.read_text())
    except FileNotFoundError:
        raise F1Error(f"missing {path.name}; is this the tutorial folder?") from None
    except tomllib.TOMLDecodeError as e:
        raise F1Error(f"{path.name} has a typo: {e}") from None
    t = data.get("tutorial", {})
    sf = data.get("snowflake", {})
    return Config(
        kit_dir=kit_dir,
        prefix=check_prefix(str(t.get("prefix", "F1T")).upper()),
        snowflake_account=str(sf.get("account", "")),
        snowflake_region=str(sf.get("region", "")),
    )


def set_prefix(kit_dir: Path, prefix: str) -> str:
    """Change the prefix in tutorial.toml (only the prefix line; comments are kept)."""
    prefix = check_prefix(prefix.upper())
    path = kit_dir / "tutorial.toml"
    text = path.read_text()
    new, count = re.subn(r'(?m)^prefix\s*=\s*"[^"]*"', f'prefix = "{prefix}"', text, count=1)
    if count != 1:
        raise F1Error(f"couldn't find the prefix line in {path.name}")
    path.write_text(new)
    return prefix
