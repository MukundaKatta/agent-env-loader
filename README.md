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

## License

MIT
