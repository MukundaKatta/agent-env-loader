"""Tests for agent_env_loader.

These tests use only the Python standard library (``unittest``) so they run
with no third-party dependencies::

    python3 -m unittest discover -s tests

They exercise the real :class:`AgentEnvLoader` implementation against an
injected ``environ`` mapping, never touching the process environment.
"""

from __future__ import annotations

import os
import sys
import unittest

# Make ``src/`` importable without an editable install so the suite runs in a
# bare environment (e.g. ``python3 -m unittest discover -s tests``).
_SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from agent_env_loader import AgentEnvLoader, EnvError  # noqa: E402

# ---------------------------------------------------------------------------
# Shared fixture data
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


class TestGet(unittest.TestCase):
    def test_get_existing(self):
        self.assertEqual(loader().get("STR"), "hello")

    def test_get_missing_raises(self):
        with self.assertRaises(EnvError):
            loader().get("MISSING")

    def test_get_missing_with_default(self):
        self.assertEqual(loader().get("MISSING", default="fallback"), "fallback")

    def test_get_default_none(self):
        self.assertIsNone(loader().get("MISSING", default=None))

    def test_get_coerces_non_string_default(self):
        self.assertEqual(loader().get("MISSING", default=123), "123")


# ---------------------------------------------------------------------------
# has
# ---------------------------------------------------------------------------


class TestHas(unittest.TestCase):
    def test_has_existing(self):
        self.assertTrue(loader().has("STR"))

    def test_has_missing(self):
        self.assertFalse(loader().has("NOPE"))

    def test_has_empty_string(self):
        # variable IS set, just to an empty string
        self.assertTrue(loader().has("EMPTY"))


# ---------------------------------------------------------------------------
# get_str
# ---------------------------------------------------------------------------


class TestGetStr(unittest.TestCase):
    def test_get_str(self):
        self.assertEqual(loader().get_str("STR"), "hello")

    def test_get_str_int_value(self):
        self.assertEqual(loader().get_str("INT"), "42")

    def test_get_str_missing_with_default(self):
        self.assertEqual(loader().get_str("MISSING", default="d"), "d")


# ---------------------------------------------------------------------------
# get_int
# ---------------------------------------------------------------------------


class TestGetInt(unittest.TestCase):
    def test_get_int(self):
        self.assertEqual(loader().get_int("INT"), 42)

    def test_get_int_missing_raises(self):
        with self.assertRaises(EnvError):
            loader().get_int("MISSING")

    def test_get_int_with_default(self):
        self.assertEqual(loader().get_int("MISSING", default=0), 0)

    def test_get_int_with_string_default(self):
        self.assertEqual(loader().get_int("MISSING", default="7"), 7)

    def test_get_int_bad_value(self):
        ldr = AgentEnvLoader(prefix="APP_", environ={**ENV, "APP_BAD": "not-a-number"})
        with self.assertRaises(EnvError):
            ldr.get_int("BAD")

    def test_get_int_bad_default_raises(self):
        with self.assertRaises(EnvError):
            loader().get_int("MISSING", default="not-an-int")


# ---------------------------------------------------------------------------
# get_float
# ---------------------------------------------------------------------------


class TestGetFloat(unittest.TestCase):
    def test_get_float(self):
        self.assertAlmostEqual(loader().get_float("FLOAT"), 3.14)

    def test_get_float_missing_with_default(self):
        self.assertAlmostEqual(loader().get_float("MISSING", default=1.0), 1.0)

    def test_get_float_bad_value(self):
        ldr = AgentEnvLoader(prefix="APP_", environ={**ENV, "APP_BAD": "xyz"})
        with self.assertRaises(EnvError):
            ldr.get_float("BAD")

    def test_get_float_bad_default_raises(self):
        with self.assertRaises(EnvError):
            loader().get_float("MISSING", default="xyz")


# ---------------------------------------------------------------------------
# get_bool
# ---------------------------------------------------------------------------


class TestGetBool(unittest.TestCase):
    def test_get_bool_true(self):
        self.assertIs(loader().get_bool("BOOL_T"), True)

    def test_get_bool_false(self):
        self.assertIs(loader().get_bool("BOOL_F"), False)

    def test_get_bool_string_true_variants(self):
        for val in ["true", "True", "TRUE", "1", "yes", "YES", "on", "ON"]:
            with self.subTest(val=val):
                ldr = AgentEnvLoader(prefix="APP_", environ={"APP_V": val})
                self.assertIs(ldr.get_bool("V"), True)

    def test_get_bool_string_false_variants(self):
        for val in ["false", "False", "FALSE", "0", "no", "NO", "off", "OFF"]:
            with self.subTest(val=val):
                ldr = AgentEnvLoader(prefix="APP_", environ={"APP_V": val})
                self.assertIs(ldr.get_bool("V"), False)

    def test_get_bool_unknown_string_raises(self):
        ldr = AgentEnvLoader(prefix="APP_", environ={"APP_V": "maybe"})
        with self.assertRaises(EnvError):
            ldr.get_bool("V")

    def test_get_bool_missing_with_default(self):
        self.assertIs(loader().get_bool("MISSING", default=True), True)


# ---------------------------------------------------------------------------
# get_list
# ---------------------------------------------------------------------------


class TestGetList(unittest.TestCase):
    def test_get_list(self):
        self.assertEqual(loader().get_list("LIST"), ["a", "b", "c"])

    def test_get_list_no_strip(self):
        self.assertEqual(loader().get_list("LIST", strip=False), ["a", " b", " c"])

    def test_get_list_custom_sep(self):
        ldr = AgentEnvLoader(prefix="APP_", environ={"APP_L": "x|y|z"})
        self.assertEqual(ldr.get_list("L", sep="|"), ["x", "y", "z"])

    def test_get_list_missing_with_default_list(self):
        self.assertEqual(loader().get_list("MISSING", default=["d"]), ["d"])

    def test_get_list_default_list_is_copied(self):
        original = ["d"]
        result = loader().get_list("MISSING", default=original)
        result.append("mutated")
        self.assertEqual(original, ["d"])

    def test_get_list_missing_with_string_default(self):
        self.assertEqual(loader().get_list("MISSING", default="a,b"), ["a", "b"])

    def test_get_list_missing_raises(self):
        with self.assertRaises(EnvError):
            loader().get_list("MISSING")


# ---------------------------------------------------------------------------
# require_str
# ---------------------------------------------------------------------------


class TestRequireStr(unittest.TestCase):
    def test_require_str_existing(self):
        self.assertEqual(loader().require_str("STR"), "hello")

    def test_require_str_missing_raises(self):
        with self.assertRaises(EnvError):
            loader().require_str("MISSING")

    def test_require_str_empty_raises(self):
        with self.assertRaises(EnvError):
            loader().require_str("EMPTY")


# ---------------------------------------------------------------------------
# require_int
# ---------------------------------------------------------------------------


class TestRequireInt(unittest.TestCase):
    def test_require_int_existing(self):
        self.assertEqual(loader().require_int("INT"), 42)

    def test_require_int_missing_raises(self):
        with self.assertRaises(EnvError):
            loader().require_int("MISSING")

    def test_require_int_empty_raises(self):
        with self.assertRaises(EnvError):
            loader().require_int("EMPTY")

    def test_require_int_bad_raises(self):
        ldr = AgentEnvLoader(prefix="APP_", environ={**ENV, "APP_BAD": "abc"})
        with self.assertRaises(EnvError):
            ldr.require_int("BAD")


# ---------------------------------------------------------------------------
# require_float
# ---------------------------------------------------------------------------


class TestRequireFloat(unittest.TestCase):
    def test_require_float_existing(self):
        self.assertAlmostEqual(loader().require_float("FLOAT"), 3.14)

    def test_require_float_missing_raises(self):
        with self.assertRaises(EnvError):
            loader().require_float("MISSING")

    def test_require_float_bad_raises(self):
        ldr = AgentEnvLoader(prefix="APP_", environ={**ENV, "APP_BAD": "nope"})
        with self.assertRaises(EnvError):
            ldr.require_float("BAD")


# ---------------------------------------------------------------------------
# check_required
# ---------------------------------------------------------------------------


class TestCheckRequired(unittest.TestCase):
    def test_check_required_all_present(self):
        loader().check_required(["STR", "INT", "FLOAT"])  # no raise

    def test_check_required_missing_raises(self):
        with self.assertRaises(EnvError) as ctx:
            loader().check_required(["STR", "NOPE", "ALSO_MISSING"])
        msg = str(ctx.exception)
        self.assertIn("NOPE", msg)
        self.assertIn("ALSO_MISSING", msg)
        # Present keys must not be reported as missing.
        self.assertNotIn("APP_STR", msg)

    def test_check_required_empty_raises(self):
        with self.assertRaises(EnvError):
            loader().check_required(["EMPTY"])


# ---------------------------------------------------------------------------
# missing
# ---------------------------------------------------------------------------


class TestMissing(unittest.TestCase):
    def test_missing_none_absent(self):
        self.assertEqual(loader().missing(["STR", "INT"]), [])

    def test_missing_some_absent(self):
        self.assertEqual(loader().missing(["STR", "NOPE", "GONE"]), ["NOPE", "GONE"])

    def test_missing_empty_string_counted(self):
        self.assertEqual(loader().missing(["EMPTY"]), ["EMPTY"])


# ---------------------------------------------------------------------------
# all_keys / snapshot
# ---------------------------------------------------------------------------


class TestIntrospection(unittest.TestCase):
    def test_all_keys(self):
        keys = loader().all_keys()
        self.assertIn("STR", keys)
        self.assertIn("INT", keys)
        self.assertEqual(keys, sorted(keys))

    def test_all_keys_strips_prefix(self):
        ldr = AgentEnvLoader(prefix="APP_", environ={"APP_A": "1", "OTHER": "2"})
        self.assertEqual(ldr.all_keys(), ["A"])

    def test_all_keys_empty_prefix_returns_all(self):
        ldr = AgentEnvLoader(prefix="", environ={"A": "1", "B": "2"})
        self.assertEqual(ldr.all_keys(), ["A", "B"])

    def test_snapshot(self):
        snap = loader().snapshot()
        self.assertEqual(snap["STR"], "hello")
        self.assertEqual(snap["INT"], "42")

    def test_snapshot_excludes_unprefixed(self):
        ldr = AgentEnvLoader(prefix="APP_", environ={"APP_A": "1", "OTHER": "2"})
        self.assertEqual(ldr.snapshot(), {"A": "1"})


# ---------------------------------------------------------------------------
# prefix / construction
# ---------------------------------------------------------------------------


class TestPrefix(unittest.TestCase):
    def test_prefix_property(self):
        self.assertEqual(loader("MY_").prefix, "MY_")

    def test_no_prefix(self):
        ldr = AgentEnvLoader(prefix="", environ={"KEY": "val"})
        self.assertEqual(ldr.get("KEY"), "val")

    def test_prefix_applied_to_error_message(self):
        with self.assertRaises(EnvError) as ctx:
            loader("APP_").get("MISSING")
        self.assertIn("APP_MISSING", str(ctx.exception))

    def test_defaults_to_os_environ(self):
        # When no environ is given, os.environ is used.
        os.environ["AEL_TEST_TOKEN"] = "live-value"
        try:
            ldr = AgentEnvLoader(prefix="AEL_TEST_")
            self.assertEqual(ldr.get("TOKEN"), "live-value")
        finally:
            del os.environ["AEL_TEST_TOKEN"]


# ---------------------------------------------------------------------------
# repr
# ---------------------------------------------------------------------------


class TestRepr(unittest.TestCase):
    def test_repr(self):
        self.assertIn("PFX_", repr(loader("PFX_")))


if __name__ == "__main__":
    unittest.main()
