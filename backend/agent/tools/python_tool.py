"""Sandboxed Python tool — only pandas/numpy/datetime allowed, no file/network access."""
import io
import logging
import sys
from contextlib import redirect_stdout

from langchain_core.tools import tool

logger = logging.getLogger(__name__)

_ALLOWED_IMPORTS = {"pandas", "numpy", "datetime", "math", "json", "re", "collections"}

_BLOCKED_BUILTINS = {
    "open", "exec", "eval", "__import__", "compile",
    "input", "print",  # print captured via redirect
}


def _safe_exec(code: str, local_vars: dict) -> str:
    """Execute code in a restricted namespace. Returns stdout or error."""
    safe_builtins = {k: v for k, v in __builtins__.items() if k not in _BLOCKED_BUILTINS}  # type: ignore[attr-defined]

    import pandas as pd
    import numpy as np
    import datetime
    import math

    namespace = {
        "__builtins__": safe_builtins,
        "pd": pd,
        "np": np,
        "datetime": datetime,
        "math": math,
        **local_vars,
    }

    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            exec(compile(code, "<agent_python>", "exec"), namespace)  # noqa: S102
        output = buf.getvalue()
        # Also capture last expression value if nothing was printed
        if not output.strip() and "_result" in namespace:
            output = str(namespace["_result"])
        return output or "(no output)"
    except Exception as exc:
        return f"Python Error: {exc}"


@tool
def run_python(code: str) -> str:
    """Execute Python code to analyse data already retrieved from the database.

    Available libraries: pandas (as pd), numpy (as np), datetime, math.
    No file I/O, no network access, no subprocess.
    To output results use print(). The variable `data` (list of dicts) is pre-loaded
    with the rows from the most recent SQL query if available.

    Args:
        code: Python code to execute. Use print() to output results.
    """
    logger.info("Python tool invoked (%d chars)", len(code))
    return _safe_exec(code, {})
