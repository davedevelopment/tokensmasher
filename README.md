# tokensmasher

Pipe/runner tool for LLM agents — stores verbose CLI output in SQLite and returns a compact summary + a reference ID. Keeps your agent's context window clean without losing information.

## Install

```bash
uv pip install -e .
```

Requires Python 3.11+.

## Usage

### Runner mode (preferred)

Wraps a command, captures its output, stores it, and prints a summary. The real exit code is preserved.

```bash
tokensmasher phpunit tests/
```

### Pipe mode

Feed output via stdin. Exit code is inferred from the output.

```bash
phpunit tests/ 2>&1 | tokensmasher
```

### Retrieval mode

Dump the full stored output when the summary isn't enough.

```bash
tokensmasher a3f9b2c1
```

## Output format

The first line is always the reference ID, followed by a compact summary. The summary format depends on the driver — see the tests for examples.

## Drivers

tokensmasher picks the right summariser based on the output content:

| Driver | Triggers on | Summary |
|---|---|---|
| **phpunit** | Output containing `PHPUnit N.N` header | Success: single OK line. Failure: `FAILURES!` block + one stacktrace frame per failing test — usually enough to diagnose without retrieving the full output |
| **pytest** | Output containing `=== test session starts ===` header | Success: `OK — <summary>`. Failure: `FAILED` + summary + per-failing-test name, first assertion error, and `file.py:line` reference. Collection error: `ERROR` + last error message + file reference |
| **generic** | Anything else (fallback) | Last 20 non-empty lines |

The generic driver is rarely worth using — it's a dumb tail. If your tool isn't listed above, just read the output directly.

## Storage

- SQLite store: `~/.local/share/tokensmasher/store.db`
- Override with `TOKENSMASHER_DB_PATH` env var
- Runs older than 7 days are garbage-collected automatically (10% chance per run)
- IDs are non-sequential 8-char hex tokens — not enumerable

## Development

```bash
uv run pytest
```
