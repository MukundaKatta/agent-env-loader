"""Tests for agent_env_loader."""

from __future__ import annotations

import pytest

from agent_env_loader import AgentEnvLoader, EnvError

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

ENV = {
    "APP_STR": "hello",
    "APP_INT": "42",
    "APP_FLOAT": "3.14",
    "APP_BOOL_T": "true",
    "APP_BOOL_F": "false",
    "APP_LIST": "a, b, c",
    "APP_EMPTY": "",
}


def loader(prefix: str = "APP_") -> AgentEnvLoader:
    return AgentEnvLoader(prefix=prefix, environ=dict(ENV))


# ---------------------------------------------------------------------------
# Basic get
# ---------------------------------------------------------------------------


def test_get_existing():
    assert loader().get("STR") == "hello"


def test_get_missing_raises():
    with pytest.raises(EnvError):
        loader().get("MISSING")


def test_get_missing_with_default():
    assert loader().get("MISSING", default="fallback") == "fallback"


def test_get_default_none():
    result = loader().get("MISSING", default=None)
    assert result is None


# ---------------------------------------------------------------------------
# has
# ---------------------------------------------------------------------------


def test_has_existing():
    assert loader().has("STR") is True


def test_has_missing():
    assert loader().has("NOPE") is False


def test_has_empty_string():
    # variable IS set, just to empty string
    assert loader().has("EMPTY") is True


# ---------------------------------------------------------------------------
# get_str
# ---------------------------------------------------------------------------


def test_get_str():
    assert loader().get_str("STR") == "hello"


def test_get_str_int_value():
    assert loader().get_str("INT") == "42"


def test_get_str_missing_with_default():
    assert loader().get_str("MISSING", default="d") == "d"


# ---------------------------------------------------------------------------
# get_int
# ---------------------------------------------------------------------------


def test_get_int():
    assert loader().get_int("INT") == 42


def test_get_int_missing_raises():
    with pytest.raises(EnvError):
        loader().get_int("MISSING")


def test_get_int_with_default():
    assert loader().get_int("MISSING", default=0) == 0


def test_get_int_bad_value():
    env = {**ENV, "APP_BAD": "not-a-number"}
    ldr = AgentEnvLoader(prefix="APP_", environ=env)
    with pytest.raises(EnvError):
        ldr.get_int("BAD")


# ---------------------------------------------------------------------------
# get_float
# ---------------------------------------------------------------------------


def test_get_float():
    assert loader().get_float("FLOAT") == pytest.approx(3.14)


def test_get_float_missing_with_default():
    assert loader().get_float("MISSING", default=1.0) == pytest.approx(1.0)


def test_get_float_bad_value():
    env = {**ENV, "APP_BAD": "xyz"}
    ldr = AgentEnvLoader(prefix="APP_", environ=env)
    with pytest.raises(EnvError):
        ldr.get_float("BAD")


# ---------------------------------------------------------------------------
# get_bool
# ---------------------------------------------------------------------------


def test_get_bool_true():
    assert loader().get_bool("BOOL_T") is True


def test_get_bool_false():
    assert loader().get_bool("BOOL_F") is False


def test_get_bool_string_true_variants():
    for val in ["true", "True", "TRUE", "1", "yes", "YES", "on", "ON"]:
        env = {"APP_V": val}
        ldr = AgentEnvLoader(prefix="APP_", environ=env)
        assert ldr.get_bool("V") is True, val


def test_get_bool_string_false_variants():
    for val in ["false", "False", "FALSE", "0", "no", "NO", "off", "OFF"]:
        env = {"APP_V": val}
        ldr = AgentEnvLoader(prefix="APP_", environ=env)
        assert ldr.get_bool("V") is False, val


def test_get_bool_unknown_string_raises():
    env = {"APP_V": "maybe"}
    ldr = AgentEnvLoader(prefix="APP_", environ=env)
    with pytest.raises(EnvError):
        ldr.get_bool("V")


def test_get_bool_missing_with_default():
    assert loader().get_bool("MISSING", default=True) is True


# ---------------------------------------------------------------------------
# get_list
# ---------------------------------------------------------------------------


def test_get_list():
    result = loader().get_list("LIST")
    assert result == ["a", "b", "c"]


def test_get_list_no_strip():
    result = loader().get_list("LIST", strip=False)
    assert result == ["a", " b", " c"]


def test_get_list_custom_sep():
    env = {"APP_L": "x|y|z"}
    ldr = AgentEnvLoader(prefix="APP_", environ=env)
    assert ldr.get_list("L", sep="|") == ["x", "y", "z"]


def test_get_list_missing_with_default_list():
    assert loader().get_list("MISSING", default=["d"]) == ["d"]


def test_get_list_missing_raises():
    with pytest.raises(EnvError):
        loader().get_list("MISSING")


# ---------------------------------------------------------------------------
# require_str
# ---------------------------------------------------------------------------


def test_require_str_existing():
    assert loader().require_str("STR") == "hello"


def test_require_str_missing_raises():
    with pytest.raises(EnvError):
        loader().require_str("MISSING")


def test_require_str_empty_raises():
    with pytest.raises(EnvError):
        loader().require_str("EMPTY")


# ---------------------------------------------------------------------------
# require_int
# ---------------------------------------------------------------------------


def test_require_int_existing():
    assert loader().require_int("INT") == 42


def test_require_int_missing_raises():
    with pytest.raises(EnvError):
        loader().require_int("MISSING")


def test_require_int_bad_raises():
    env = {**ENV, "APP_BAD": "abc"}
    ldr = AgentEnvLoader(prefix="APP_", environ=env)
    with pytest.raises(EnvError):
        ldr.require_int("BAD")


# ---------------------------------------------------------------------------
# require_float
# ---------------------------------------------------------------------------


def test_require_float_existing():
    assert loader().require_float("FLOAT") == pytest.approx(3.14)


def test_require_float_missing_raises():
    with pytest.raises(EnvError):
        loader().require_float("MISSING")


# ---------------------------------------------------------------------------
# check_required
# ---------------------------------------------------------------------------


def test_check_required_all_present():
    loader().check_required(["STR", "INT", "FLOAT"])  # no raise


def test_check_required_missing_raises():
    with pytest.raises(EnvError) as exc_info:
        loader().check_required(["STR", "NOPE", "ALSO_MISSING"])
    msg = str(exc_info.value)
    assert "NOPE" in msg
    assert "ALSO_MISSING" in msg


def test_check_required_empty_raises():
    with pytest.raises(EnvError):
        loader().check_required(["EMPTY"])


# ---------------------------------------------------------------------------
# missing
# ---------------------------------------------------------------------------


def test_missing_none_absent():
    assert loader().missing(["STR", "INT"]) == []


def test_missing_some_absent():
    result = loader().missing(["STR", "NOPE", "GONE"])
    assert result == ["NOPE", "GONE"]


def test_missing_empty_string_counted():
    assert loader().missing(["EMPTY"]) == ["EMPTY"]


# ---------------------------------------------------------------------------
# all_keys / snapshot
# ---------------------------------------------------------------------------


def test_all_keys():
    keys = loader().all_keys()
    assert "STR" in keys
    assert "INT" in keys
    assert keys == sorted(keys)


def test_snapshot():
    snap = loader().snapshot()
    assert snap["STR"] == "hello"
    assert snap["INT"] == "42"


# ---------------------------------------------------------------------------
# prefix
# ---------------------------------------------------------------------------


def test_prefix_property():
    assert loader("MY_").prefix == "MY_"


def test_no_prefix():
    env = {"KEY": "val"}
    ldr = AgentEnvLoader(prefix="", environ=env)
    assert ldr.get("KEY") == "val"


def test_prefix_applied_to_error_message():
    with pytest.raises(EnvError) as exc_info:
        loader("APP_").get("MISSING")
    assert "APP_MISSING" in str(exc_info.value)


# ---------------------------------------------------------------------------
# repr
# ---------------------------------------------------------------------------


def test_repr():
    r = repr(loader("PFX_"))
    assert "PFX_" in r
