"""Defense in depth: read-only SQLite, allowlisted authorizer, bounded execution."""

import sqlite3
import time
from collections import Counter
from pathlib import Path

TABLES = {"shipments", "routes", "ports", "customers"}
FUNCTIONS = {
    "sum",
    "count",
    "avg",
    "min",
    "max",
    "round",
    "substr",
    "strftime",
    "julianday",
    "nullif",
    "coalesce",
    "abs",
    "lower",
    "upper",
}


class GuardrailError(ValueError):
    pass


def execute_readonly(path, sql, row_limit=200, deadline_seconds=0.35, instruction_budget=250000):
    if not isinstance(sql, str) or not sql.strip() or len(sql) > 12000:
        raise GuardrailError("Query must be nonempty text under 12,000 characters.")
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True, timeout=0.2)
    denied = []
    accessed = set()
    started = time.monotonic()
    instructions = 0

    def authorize(action, arg1, arg2, db, trigger):
        if action == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        # SQLite can report db=None for the empty-column COUNT(*) optimization.
        if (
            action == sqlite3.SQLITE_READ
            and (db == "main" or (db is None and arg2 == ""))
            and arg1 in TABLES
        ):
            accessed.add(arg1)
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in FUNCTIONS:
            return sqlite3.SQLITE_OK
        denied.append(f'operation={action}, object={arg1 or arg2 or "unknown"}')
        return sqlite3.SQLITE_DENY

    def progress():
        nonlocal instructions
        instructions += 1000
        return instructions > instruction_budget or time.monotonic() - started > deadline_seconds

    try:
        con.execute("PRAGMA query_only=ON")
        con.execute("PRAGMA trusted_schema=OFF")
        con.enable_load_extension(False)
        con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100000)
        con.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 12000)
        con.set_authorizer(authorize)
        con.set_progress_handler(progress, 1000)
        # execute(), not executescript(): SQLite rejects stacked statements.
        cur = con.execute(sql)
        if not cur.description:
            raise GuardrailError("Only result-returning read queries are permitted.")
        rows = cur.fetchmany(row_limit + 1)
        truncated = len(rows) > row_limit
        return {
            "columns": [c[0] for c in cur.description],
            "rows": [list(r) for r in rows[:row_limit]],
            "truncated": truncated,
            "tables": sorted(accessed),
            "execution_ms": round((time.monotonic() - started) * 1000, 2),
        }
    except (sqlite3.Error, OverflowError) as exc:
        if denied:
            raise GuardrailError("Blocked by the database authorizer: " + denied[0]) from exc
        raise GuardrailError("Query rejected or resource budget exceeded: " + str(exc)) from exc
    finally:
        con.close()


def equivalent(actual, reference):
    """Compare full capped result multisets, including duplicates; ignore column aliases/order."""
    if actual["truncated"] or reference["truncated"]:
        return False

    def normalize(row):
        return tuple(round(v, 4) if isinstance(v, (int, float)) else v for v in row)

    return len(actual["columns"]) == len(reference["columns"]) and Counter(
        normalize(r) for r in actual["rows"]
    ) == Counter(normalize(r) for r in reference["rows"])
