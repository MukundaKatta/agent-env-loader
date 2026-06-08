# agent-env-loader

Typed environment-variable loader for LLM agents.

```python
import os
from agent_env_loader import AgentEnvLoader

os.environ["MYAPP_API_KEY"] = "sk-placeholder"
os.environ["MYAPP_MAX_TOKENS"] = "4096"
os.environ["MYAPP_STREAM"] = "true"

loader = AgentEnvLoader(prefix="MYAPP_")

key    = loader.require_str("API_KEY")
tokens = loader.require_int("MAX_TOKENS")
stream = loader.get_bool("STREAM", default=False)
temp   = loader.get_float("TEMPERATURE", default=0.7)
tags   = loader.get_list("TAGS", default=[], sep=",")

# Validate up-front — reports ALL missing keys at once
loader.check_required(["API_KEY", "MAX_TOKENS"])
```

## Install

```bash
pip install agent-env-loader
```

## Features

- Optional key prefix applied automatically to every lookup
- Typed getters: `get_str`, `get_int`, `get_float`, `get_bool`, `get_list`
- Bool coercion: `true/false`, `1/0`, `yes/no`, `on/off` (case-insensitive)
- Required variants: `require_str`, `require_int`, `require_float`
- `check_required(keys)` reports **all** missing keys in one error
- `missing(keys)` returns the list of absent/empty keys without raising
- `all_keys()` and `snapshot()` for introspection
- Zero dependencies

## API

```python
loader = AgentEnvLoader(prefix="APP_", environ=None)

loader.get(key, default=...)         -> str
loader.get_str(key, default=...)     -> str
loader.get_int(key, default=...)     -> int
loader.get_float(key, default=...)   -> float
loader.get_bool(key, default=...)    -> bool
loader.get_list(key, default=...,    -> list[str]
                sep=",", strip=True)

loader.require_str(key)              -> str   # raises if absent/empty
loader.require_int(key)              -> int
loader.require_float(key)            -> float

loader.has(key)                      -> bool
loader.check_required(keys)          -> None  # raises listing all missing
loader.missing(keys)                 -> list[str]

loader.all_keys()                    -> list[str]  # prefix stripped, sorted
loader.snapshot()                    -> dict[str, str]
loader.prefix                        -> str
```

## Error handling

Every failure raises `EnvError` (a subclass of `Exception`) with a message
that names the *full* key (prefix included):

```python
from agent_env_loader import AgentEnvLoader, EnvError

loader = AgentEnvLoader(prefix="MYAPP_")

try:
    port = loader.require_int("PORT")
except EnvError as exc:
    print(f"bad config: {exc}")
    # bad config: Required environment variable 'MYAPP_PORT' is not set or empty
```

- `get_*` with no `default` raises when the variable is absent.
- `get_*` with a `default` returns (and coerces) the default when absent.
- `get_int` / `get_float` raise if the value (or default) cannot be converted.
- `get_bool` raises on any string outside the accepted true/false set.
- `require_*` treat an empty string as missing and always raise.

## Typing

The package ships a PEP 561 `py.typed` marker, so type checkers such as
mypy and pyright pick up the inline type hints with no extra configuration.

## Development

The test suite uses only the Python standard library (`unittest`) and needs
no third-party dependencies:

```bash
python3 -m unittest discover -s tests
```

If you prefer, the optional dev extras provide `pytest` and `ruff`:

```bash
pip install -e ".[dev]"
ruff check src tests
pytest tests/ -q
```

## License

MIT
