"""
Light tests — enough to show how you'd test an agent scaffold without burning
API calls on every CI run. These exercise the deterministic parts: the audit
trace and the query tool's cost guard. The agent loop itself is non-
deterministic and should be tested with ADK's evaluation harness (see
ARCHITECTURE.md), not asserted on exact output.

    pip install pytest && pytest
"""

import os

os.environ.setdefault("BQ_PROJECT", "test")
os.environ.setdefault("BQ_DATASET", "demo")

from agent.audit.trace import Trace


def test_trace_records_and_renders():
    t = Trace()
    t.record("Listed tables", note="3 tables")
    t.record("Bad join", status="failed", note="column not found")
    t.record("Retried join", status="retry")
    md = t.as_markdown()
    assert "1. ✅ Listed tables" in md
    assert "❌" in md and "⚠️" in md
    assert len(t.steps) == 3


def test_query_tool_rejects_non_select():
    from agent.tools.bigquery_query import run_query

    out = run_query("DELETE FROM demo.orders")
    assert "error" in out
    assert "read-only" in out["error"].lower()


def test_query_tool_rejects_dml_disguised():
    from agent.tools.bigquery_query import run_query

    out = run_query("UPDATE demo.orders SET amount = 0")
    assert "error" in out
