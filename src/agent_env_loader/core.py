"""Typed environment-variable loader for LLM agents.

Read, validate, and coerce environment variables into typed values.
Supports prefixes, required-key enforcement, defaults, and bool
coercion for common string representations.

Example::

    import os
    from agent_env_loader import AgentEnvLoader

    os.environ["MYAPP_API_KEY"] = "sk-placeholder"
    os.environ["MYAPP_MAX_TOKENS"] = "4096"
    os.environ["MYAPP_STREAM"] = "true"

    loader = AgentEnvLoader(prefix="MYAPP_")
    key     = loader.require_str("API_KEY")
    tokens  = loader.require_int("MAX_TOKENS")
    stream  = loader.get_bool("STREAM", default=False)
    temp    = loader.get_float("TEMPERATURE", default=0.7)

    # Validate a set of required keys up-front
    loader.check_required(["API_KEY", "MAX_TOKENS"])
"""

from __future__ import annotations

import os
from typing import Any


class EnvError(Exception):
    """Raised for missing required variables or type-conversion failures."""


class AgentEnvLoader:
    """Typed environment-variable loader with optional key prefix.

    All ``get_*`` methods accept an optional *default* and return it
    when the variable is absent. All ``require_*`` methods raise
    :class:`EnvError` when the variable is absent or empty.

    Args:
        prefix:  String prepended to every key lookup (e.g. ``"MYAPP_"``).
        environ: Mapping to read from (defaults to ``os.environ``).
    """

    def __init__(
        self,
        prefix: str = "",
        environ: dict[str, str] | None = None,
    ) -> None:
        self._prefix = prefix
        self._env: dict[str, str] = os.environ if environ is None else environ

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _full_key(self, key: str) -> str:
        return f"{self._prefix}{key}"

    def _raw(self, key: str) -> str | None:
        return self._env.get(self._full_key(key))

    _MISSING = object()

    # ------------------------------------------------------------------
    # Raw read
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = _MISSING) -> str:
        """Return raw string value for *key*.

        Raises :class:`EnvError` if absent and no *default* given.
        """
        val = self._raw(key)
        if val is not None:
            return val
        if default is not AgentEnvLoader._MISSING:
            return str(default) if default is not None else default  # type: ignore[return-value]
        raise EnvError(
            f"Environment variable {self._full_key(key)!r} is not set"
        )

    def has(self, key: str) -> bool:
        """Return ``True`` if the variable is set (even if empty)."""
        return self._full_key(key) in self._env

    # ------------------------------------------------------------------
    # Typed reads (optional)
    # ------------------------------------------------------------------

    def get_str(self, key: str, default: Any = _MISSING) -> str:
        """Return value as ``str``."""
        return self.get(key, default)

    def get_int(self, key: str, default: Any = _MISSING) -> int:
        """Return value as ``int``.

        Raises :class:`EnvError` on conversion failure.
        """
        raw = self._raw(key)
        if raw is None:
            if default is not AgentEnvLoader._MISSING:
                try:
                    return int(default)
                except (TypeError, ValueError) as exc:
                    raise EnvError(
                        f"Cannot convert default {default!r} to int"
                    ) from exc
            raise EnvError(
                f"Environment variable {self._full_key(key)!r} is not set"
            )
        try:
            return int(raw)
        except ValueError as exc:
            raise EnvError(
                f"Cannot convert {self._full_key(key)!r}={raw!r} to int"
            ) from exc

    def get_float(self, key: str, default: Any = _MISSING) -> float:
        """Return value as ``float``.

        Raises :class:`EnvError` on conversion failure.
        """
        raw = self._raw(key)
        if raw is None:
            if default is not AgentEnvLoader._MISSING:
                try:
                    return float(default)
                except (TypeError, ValueError) as exc:
                    raise EnvError(
                        f"Cannot convert default {default!r} to float"
                    ) from exc
            raise EnvError(
                f"Environment variable {self._full_key(key)!r} is not set"
            )
        try:
            return float(raw)
        except ValueError as exc:
            raise EnvError(
                f"Cannot convert {self._full_key(key)!r}={raw!r} to float"
            ) from exc

    def get_bool(self, key: str, default: Any = _MISSING) -> bool:
        """Return value as ``bool``.

        Strings ``"true"``/``"1"``/``"yes"``/``"on"`` → ``True``;
        ``"false"``/``"0"``/``"no"``/``"off"`` → ``False``.
        Case-insensitive. Raises :class:`EnvError` for unknown strings.
        """
        raw = self._raw(key)
        if raw is None:
            if default is not AgentEnvLoader._MISSING:
                return bool(default)
            raise EnvError(
                f"Environment variable {self._full_key(key)!r} is not set"
            )
        return self._coerce_bool(raw, self._full_key(key))

    @staticmethod
    def _coerce_bool(raw: str, full_key: str) -> bool:
        low = raw.lower()
        if low in {"true", "1", "yes", "on"}:
            return True
        if low in {"false", "0", "no", "off"}:
            return False
        raise EnvError(
            f"Cannot convert {full_key!r}={raw!r} to bool; "
            f"use true/false/1/0/yes/no/on/off"
        )

    def get_list(
        self,
        key: str,
        default: Any = _MISSING,
        *,
        sep: str = ",",
        strip: bool = True,
    ) -> list[str]:
        """Return value split into a list of strings.

        Args:
            key:     Variable name (prefix is applied automatically).
            default: Value to return when absent (before split).
            sep:     Delimiter used to split the string.
            strip:   Strip whitespace from each element when ``True``.
        """
        raw = self._raw(key)
        if raw is None:
            if default is not AgentEnvLoader._MISSING:
                if isinstance(default, list):
                    return list(default)
                raw = str(default)
            else:
                raise EnvError(
                    f"Environment variable {self._full_key(key)!r} is not set"
                )
        parts = raw.split(sep)
        if strip:
            parts = [p.strip() for p in parts]
        return parts

    # ------------------------------------------------------------------
    # Required reads (raise on missing)
    # ------------------------------------------------------------------

    def require_str(self, key: str) -> str:
        """Return value as ``str``; raise if absent or empty."""
        raw = self._raw(key)
        if not raw:
            raise EnvError(
                f"Required environment variable {self._full_key(key)!r} "
                f"is not set or empty"
            )
        return raw

    def require_int(self, key: str) -> int:
        """Return value as ``int``; raise if absent, empty, or non-integer."""
        raw = self._raw(key)
        if not raw:
            raise EnvError(
                f"Required environment variable {self._full_key(key)!r} "
                f"is not set or empty"
            )
        try:
            return int(raw)
        except ValueError as exc:
            raise EnvError(
                f"Cannot convert {self._full_key(key)!r}={raw!r} to int"
            ) from exc

    def require_float(self, key: str) -> float:
        """Return value as ``float``; raise if absent, empty, or non-numeric."""
        raw = self._raw(key)
        if not raw:
            raise EnvError(
                f"Required environment variable {self._full_key(key)!r} "
                f"is not set or empty"
            )
        try:
            return float(raw)
        except ValueError as exc:
            raise EnvError(
                f"Cannot convert {self._full_key(key)!r}={raw!r} to float"
            ) from exc

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def check_required(self, keys: list[str]) -> None:
        """Raise :class:`EnvError` listing all missing/empty keys.

        Checks all keys before raising so you get the full list at once.
        """
        missing = [k for k in keys if not self._raw(k)]
        if missing:
            full = [self._full_key(k) for k in missing]
            raise EnvError(
                f"Required environment variables not set: {full}"
            )

    def missing(self, keys: list[str]) -> list[str]:
        """Return the subset of *keys* that are absent or empty."""
        return [k for k in keys if not self._raw(k)]

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    @property
    def prefix(self) -> str:
        """The key prefix this loader was created with."""
        return self._prefix

    def all_keys(self) -> list[str]:
        """Return sorted list of env var names that match the prefix.

        The returned names have the prefix stripped.
        """
        result = []
        for k in self._env:
            if k.startswith(self._prefix):
                result.append(k[len(self._prefix):])
        return sorted(result)

    def snapshot(self) -> dict[str, str]:
        """Return a copy of all env vars matching the prefix (prefix stripped)."""
        return {
            k[len(self._prefix):]: v
            for k, v in self._env.items()
            if k.startswith(self._prefix)
        }

    # ------------------------------------------------------------------
    # Dunder
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        return f"AgentEnvLoader(prefix={self._prefix!r})"
