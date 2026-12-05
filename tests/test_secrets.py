import pytest

from f1 import secrets
from f1.errors import F1Error


def test_info_lines_name_prompt_and_no_value(cfg):
    service, account, prompt = secrets.info_lines(cfg.names, "dbt_token").split("\n")
    assert (service, account) == ("f1-tutorial", "F1T.dbt_token")
    assert "Keychain" in prompt


def test_unknown_secret_refused(cfg):
    with pytest.raises(F1Error, match="unknown secret"):
        secrets.info_lines(cfg.names, "snowflake_password")
