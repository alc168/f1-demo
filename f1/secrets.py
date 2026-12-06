"""Secrets live in the macOS login Keychain. They are never printed, logged or passed on a command line.

Writing a secret is done by `bin/f1-secret` (a shell script with a native hidden-input dialog), because macOS kills
uv's Python if it opens that dialog itself. This module only names, reads and deletes the items.
"""
from __future__ import annotations

import subprocess

from .config import Names
from .errors import F1Error

# name -> what the dialog asks for. Only these names can be stored.
SECRETS = {
    "fivetran_api_key": "Paste your Fivetran API KEY (Fivetran > your name > API key). It goes straight into "
                        "your Mac's Keychain; the AI never sees it.",
    "fivetran_api_secret": "Paste your Fivetran API SECRET (shown once, next to the key). It goes straight into "
                           "your Mac's Keychain; the AI never sees it.",
    "dbt_token": "Paste your dbt personal access token. It goes straight into your Mac's Keychain; the AI never "
                 "sees it.",
    "selftest": "Test only: type any word (not a real secret), then press Save.",
}


# The shortest value that can be this secret. A pasted verification code or a stray word is far shorter, and
# storing it only fails later, with an error that doesn't say the paste was wrong.
MIN_LENGTH = {"fivetran_api_key": 8, "fivetran_api_secret": 8, "dbt_token": 20}


def problem(name: str, value: str) -> str | None:
    """Why this value can't be the secret `name`, or None if it looks right. Never repeats the value."""
    check_name(name)
    if name == "selftest":
        return None
    if any(c.isspace() for c in value):
        return "it contains a space or line break; copy the value again, only the value itself"
    if len(value) < MIN_LENGTH[name]:
        hint = (" A dbt personal access token starts with dbtu_ and is about 55 characters." if name == "dbt_token"
                else "")
        return f"it is only {len(value)} characters, too short to be this secret (the Copy button may not have " \
               f"copied it, so something else was pasted).{hint}"
    if name == "dbt_token" and value.startswith(("dbtc_", "dbts_")):
        return "that looks like a dbt service token; the tutorial needs a personal access token (starts with dbtu_)"
    return None


def check_name(name: str) -> str:
    if name not in SECRETS:
        raise F1Error(f"unknown secret '{name}' (known: {', '.join(n for n in SECRETS if n != 'selftest')})")
    return name


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(["/usr/bin/security", *args], capture_output=True, text=True)


def read(names: Names, name: str) -> str | None:
    r = _run(["find-generic-password", "-s", names.keychain_service, "-a", names.keychain_account(check_name(name)),
              "-w"])
    return r.stdout.rstrip("\n") if r.returncode == 0 else None


def exists(names: Names, name: str) -> bool:
    r = _run(["find-generic-password", "-s", names.keychain_service, "-a", names.keychain_account(check_name(name))])
    return r.returncode == 0


def delete(names: Names, name: str) -> bool:
    r = _run(["delete-generic-password", "-s", names.keychain_service, "-a", names.keychain_account(name)])
    return r.returncode == 0


def info_lines(names: Names, name: str) -> str:
    """Three lines for bin/f1-secret: Keychain service, account, dialog prompt. Contains no secret."""
    return "\n".join([names.keychain_service, names.keychain_account(check_name(name)), SECRETS[name]])
