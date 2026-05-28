"""
The query tool — with the cost guards from production fire #1 baked in.

In the talk, the first fire was a 14x bill: agents running thousands of full
table scans because they didn't respect partitions. So this tool does what the
fixed system does:

  * It runs a dry run first to estimate bytes scanned.
  * It refuses queries projected to exceed MAX_BYTES_BILLED.
  * It uses maximum_bytes_billed as a hard backstop so a single query can never
    blow the budget even if the estimate is wrong.

This is the single most important file to copy into a real deployment. An
autonomous system that can write its own SQL needs a hard cost ceiling it
cannot talk its way past.
"""

from __future__ import annotations

import os

from google.cloud import bigquery

from agent.audit.trace import get_trace

_PROJECT = os.environ.get("BQ_PROJECT")

# Hard ceiling per query. Default 1 GB. Tune for your dataset, but keep it a
# HARD number, not a suggestion — the whole point is that the agent cannot
# exceed it no matter what it decides to do.
MAX_BYTES_BILLED = int(os.environ.get("MAX_BYTES_BILLED", str(1 * 1024**3)))


def run_query(sql: str) -> dict:
    """Run a read-only BigQuery SQL query and return up to 100 rows.

    Before running, this estimates how many bytes the query will scan and
    refuses queries that would exceed the configured cost ceiling. If you get a
    'too expensive' error, narrow the query: add a WHERE filter on the
    partition column, select fewer columns, or aggregate. Never try to work
    around the limit by splitting one scan into many.

    Args:
        sql: a single SELECT statement. DML/DDL is rejected.
    """
    trace = get_trace()
    stripped = sql.strip().rstrip(";").lstrip().lower()
    if not stripped.startswith(("select", "with")):
        trace.record("Rejected non-SELECT query", status="failed", note="read-only tool")
        return {"error": "Only SELECT/WITH queries are allowed. This tool is read-only."}

    client = bigquery.Client(project=_PROJECT)

    # Dry run: estimate cost before committing.
    dry = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
    try:
        est = client.query(sql, job_config=dry)
        bytes_scanned = est.total_bytes_processed or 0
    except Exception as e:  # noqa: BLE001 - syntax/schema error; let the model fix it
        trace.record("Query failed validation", status="failed", note=str(e)[:140], query=sql)
        return {"error": str(e)}

    if bytes_scanned > MAX_BYTES_BILLED:
        gb = bytes_scanned / 1024**3
        cap = MAX_BYTES_BILLED / 1024**3
        trace.record(
            "Refused query over cost ceiling",
            status="failed",
            note=f"would scan {gb:.2f} GB, cap is {cap:.2f} GB",
            query=sql,
        )
        return {
            "error": f"Query would scan {gb:.2f} GB, exceeding the {cap:.2f} GB ceiling. "
            "Narrow it with a partition filter or aggregation."
        }

    # Real run, with a hard backstop in case the estimate was wrong.
    cfg = bigquery.QueryJobConfig(maximum_bytes_billed=MAX_BYTES_BILLED)
    try:
        rows = [dict(r) for r in client.query(sql, job_config=cfg).result(max_results=100)]
        mb = bytes_scanned / 1024**2
        trace.record(
            "Ran query",
            note=f"{len(rows)} rows, ~{mb:.1f} MB scanned",
            query=sql,
        )
        return {"rows": rows, "row_count": len(rows), "mb_scanned": round(mb, 1)}
    except Exception as e:  # noqa: BLE001
        trace.record("Query failed at execution", status="failed", note=str(e)[:140], query=sql)
        return {"error": str(e)}
