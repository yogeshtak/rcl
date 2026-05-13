"""Read-only SQL tool with statement validation, row cap, and timeout."""
import logging
import signal
from contextlib import contextmanager
from typing import Any

import sqlparse
from langchain_core.tools import tool
from sqlalchemy import create_engine, text

from agent.config import settings

logger = logging.getLogger(__name__)

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(
            settings.database_url,
            connect_args={"check_same_thread": False},
        )
    return _engine


def _is_read_only(sql: str) -> bool:
    """Return True only for SELECT / WITH...SELECT statements."""
    parsed = sqlparse.parse(sql.strip())
    if not parsed:
        return False
    stmt = parsed[0]
    stmt_type = stmt.get_type()
    return stmt_type in ("SELECT", "UNKNOWN") and sql.strip().upper().lstrip().startswith(
        ("SELECT", "WITH")
    )


@contextmanager
def _timeout(seconds: int):
    def _handler(signum, frame):
        raise TimeoutError(f"SQL query exceeded {seconds}s timeout")

    old = signal.signal(signal.SIGALRM, _handler)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def run_sql(query: str) -> dict[str, Any]:
    """Execute a read-only SQL query. Returns {columns, rows, row_count, truncated}."""
    query = query.strip()
    if not _is_read_only(query):
        return {
            "error": "Only SELECT queries are allowed. Rejected: " + query[:80],
            "columns": [],
            "rows": [],
            "row_count": 0,
            "truncated": False,
        }

    try:
        engine = get_engine()
        with _timeout(settings.sql_timeout_seconds):
            with engine.connect() as conn:
                result = conn.execute(text(query))
                columns = list(result.keys())
                rows = [dict(zip(columns, row)) for row in result.fetchmany(settings.max_sql_rows_returned + 1)]

        truncated = len(rows) > settings.max_sql_rows_returned
        if truncated:
            rows = rows[: settings.max_sql_rows_returned]

        logger.info("SQL OK — %d rows returned (truncated=%s)", len(rows), truncated)
        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": truncated,
            "error": None,
        }
    except TimeoutError as exc:
        return {"error": str(exc), "columns": [], "rows": [], "row_count": 0, "truncated": False}
    except Exception as exc:
        logger.warning("SQL error: %s", exc)
        return {"error": str(exc), "columns": [], "rows": [], "row_count": 0, "truncated": False}


@tool
def execute_sql(query: str) -> str:
    """Execute a read-only SQL SELECT query against the shipment database and return results as a markdown table.

    The database has one table: `shipments` with CPG order and inventory data.
    Always use SELECT statements only. Never use INSERT, UPDATE, DELETE, or DROP.
    Column names with spaces or special characters must be quoted with double quotes, e.g. "Sales Doc.".

    Args:
        query: A valid SQL SELECT statement.
    """
    result = run_sql(query)
    if result.get("error"):
        return f"SQL Error: {result['error']}"

    rows = result["rows"]
    if not rows:
        return "Query returned 0 rows."

    columns = result["columns"]
    header = " | ".join(columns)
    sep = " | ".join(["---"] * len(columns))
    body_lines = []
    for row in rows[:50]:  # limit markdown output to 50 rows for token efficiency
        body_lines.append(" | ".join(str(row.get(c, "")) for c in columns))

    note = ""
    if result["truncated"]:
        note = f"\n\n> **Note:** Results truncated to {settings.max_sql_rows_returned} rows."
    if len(rows) > 50:
        note += f"\n> Showing first 50 of {len(rows)} rows in this view."

    return f"| {header} |\n| {sep} |\n" + "\n".join(f"| {r} |" for r in body_lines) + note
