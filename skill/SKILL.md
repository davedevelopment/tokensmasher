---
name: tokensmasher
description: Use tokensmasher to compress verbose CLI output into compact summaries stored in SQLite. Suitable for use with pytest, phpunit
---

# tokensmasher — Output Compression Skill

tokensmasher stores full command output in SQLite and returns a compact summary + a reference ID. Use it to avoid flooding context with verbose tool output.

## Drivers — only use tokensmasher for these

| Driver | Summary behaviour |
|---|---|
| **pytest** | Success: single OK line. Failure: `FAILED` block + short stacktraces |
| **phpunit** | Success: single OK line. Failure: `FAILURES!` block + short stacktraces |
| **generic** | Last 20 non-empty lines — essentially tail, this is a fallback and rarely useful |

If the command you're running isn't a named driver, skip tokensmasher and read the output directly.

## How to use it

**Runner mode** — preferred, captures the real exit code:
```bash
tokensmasher phpunit tests/foo.php
```

**Pipe mode** — exit code inferred from output:
```bash
phpunit tests/foo.php 2>&1 | tokensmasher
```

**Retrieve full output** — when the summary isn't enough:
```bash
tokensmasher a3f9b2c1
```

## Output format

The first line is always the reference ID, then the compact summary:
```
tokensmasher#a3f9b2c1
OK (22 tests, 62 assertions)
```

## When to retrieve full output

Only retrieve when the compact summary genuinely isn't enough. The ID is your escape hatch — no need to ask the user, just run the retrieval command.

## Notes

- The SQLite store is at `~/.local/share/tokensmasher/store.db`
- Old runs are garbage-collected automatically after 7 days
