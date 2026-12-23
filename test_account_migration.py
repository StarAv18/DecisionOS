"""Exercise the new account transfer guards without production credentials."""
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from account_migration import validate_target, copy_or_verify, TARGET_HOST, SOURCE_HOST


def engine(host, database):
    return SimpleNamespace(url=SimpleNamespace(host=host, database=database))


def test_target_accepts_direct_and_pooled_writer():
    validate_target(engine(TARGET_HOST, "decisionos"))
    validate_target(engine(TARGET_HOST.replace(".", "-pooler.", 1), "decisionos"))


@pytest.mark.parametrize("host,database", [(SOURCE_HOST, "decisionos"), (TARGET_HOST, "neondb")])
def test_wrong_target_is_rejected(host, database):
    with pytest.raises(ValueError, match="Wrong new"):
        validate_target(engine(host, database))


def test_wrong_source_is_rejected_before_transfer():
    with pytest.raises(ValueError, match="Wrong previously"):
        copy_or_verify(engine("unexpected.example", "neondb"), engine(TARGET_HOST, "decisionos"), "copy")


def test_unknown_phase_is_rejected():
    with pytest.raises(ValueError, match="Invalid migration phase"):
        copy_or_verify(None, engine(TARGET_HOST, "decisionos"), "unknown")
