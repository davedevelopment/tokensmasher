import os
import secrets
import sqlite3
from pathlib import Path


def _default_db_path() -> Path:
    if env := os.environ.get("TOKENSMASHER_DB_PATH"):
        return Path(env)
    return Path.home() / ".local" / "share" / "tokensmasher" / "store.db"


DB_PATH = _default_db_path()

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    driver TEXT,
    command TEXT,
    exit_code INTEGER,
    full_output TEXT,
    summary TEXT
);
"""


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute(SCHEMA)
    # Migrate from old integer id schema if needed
    cols = conn.execute("PRAGMA table_info(runs)").fetchall()
    if cols and dict(cols[0])["type"].upper() == "INTEGER":
        conn.execute("DROP TABLE runs")
        conn.execute(SCHEMA)
    conn.commit()


def store_run(
    *,
    driver: str,
    command: str | None,
    exit_code: int | None,
    full_output: str,
    summary: str,
) -> str:
    """Persist a run and return its ID."""
    run_id = secrets.token_hex(4)
    conn = _connect()
    conn.execute(
        """
        INSERT INTO runs (id, driver, command, exit_code, full_output, summary)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (run_id, driver, command, exit_code, full_output, summary),
    )
    conn.commit()
    conn.close()
    return run_id


def fetch_run(run_id: str) -> sqlite3.Row | None:
    """Fetch a single run by ID."""
    conn = _connect()
    row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    conn.close()
    return row


def delete_old_runs(older_than_days: int = 7) -> int:
    """Delete runs older than *older_than_days* and return the count removed."""
    conn = _connect()
    cursor = conn.execute(
        "DELETE FROM runs WHERE created_at < datetime('now', ?)",
        (f"-{older_than_days} days",),
    )
    count: int = cursor.rowcount
    conn.commit()
    conn.close()
    return count
