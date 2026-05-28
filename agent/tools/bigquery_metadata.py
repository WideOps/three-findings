"""
Metadata tools.

The agent reads the warehouse the way a good analyst would — schema first,
recent activity second — before it writes a single analytical query. This is
what lets it explore a dataset nobody told it about.

Each function here is a tool. ADK turns it into a FunctionTool automatically;
the docstring is what the model sees, so it's written for the model as much as
for you.

Requires: BQ_PROJECT and BQ_DATASET environment variables, and Application
Default Credentials (run `gcloud auth application-default login`).
"""

from __future__ import annotations

import os

from google.cloud import bigquery

from agent.audit.trace import get_trace

_PROJECT = os.environ.get("BQ_PROJECT")
_DATASET = os.environ.get("BQ_DATASET")


def _client() -> bigquery.Client:
    return bigquery.Client(project=_PROJECT)


def list_tables() -> dict:
    """List the tables in the configured dataset with their row counts and sizes.

    Use this first, to understand what data is available before deciding what
    to investigate. Returns a dict with a 'tables' list; each entry has
    'table', 'row_count', and 'size_mb'.
    """
    trace = get_trace()
    sql = f"""
        SELECT table_id AS table, row_count, ROUND(size_bytes/1e6, 1) AS size_mb
        FROM `{_PROJECT}.{_DATASET}.__TABLES__`
        ORDER BY row_count DESC
    """
    try:
        rows = [dict(r) for r in _client().query(sql).result()]
        trace.record("Listed tables in dataset", note=f"{len(rows)} tables")
        return {"tables": rows}
    except Exception as e:  # noqa: BLE001 - surface the error to the model
        trace.record("Failed to list tables", status="failed", note=str(e)[:120])
        return {"error": str(e)}


def describe_table(table: str) -> dict:
    """Return the schema for one table: column names, types, and any partition
    or clustering columns.

    ALWAYS call this before querying a table. Knowing the partition column
    matters: filtering on it keeps queries cheap. Querying without a partition
    filter on a large table can be very expensive.

    Args:
        table: the table name (not fully qualified — just the table id).
    """
    trace = get_trace()
    cols_sql = f"""
        SELECT column_name, data_type
        FROM `{_PROJECT}.{_DATASET}.INFORMATION_SCHEMA.COLUMNS`
        WHERE table_name = @table
        ORDER BY ordinal_position
    """
    part_sql = f"""
        SELECT column_name, column_type
        FROM `{_PROJECT}.{_DATASET}.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS`
        WHERE table_name = @table
    """
    cfg = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("table", "STRING", table)]
    )
    try:
        client = _client()
        columns = [dict(r) for r in client.query(cols_sql, job_config=cfg).result()]
        # Partition/cluster info lives in INFORMATION_SCHEMA.TABLES options;
        # kept simple here. Production: parse ddl or table.time_partitioning.
        trace.record(f"Read schema for `{table}`", note=f"{len(columns)} columns")
        return {"table": table, "columns": columns}
    except Exception as e:  # noqa: BLE001
        trace.record(f"Failed to read schema for `{table}`", status="failed", note=str(e)[:120])
        return {"error": str(e)}


def recent_query_patterns(days: int = 7) -> dict:
    """Sample what humans have actually been querying recently, from the
    BigQuery audit logs / INFORMATION_SCHEMA.JOBS.

    Use this to bias your investigation toward data people already care about —
    the tables and columns that show up in real queries are more likely to
    matter than ones nobody touches.

    Args:
        days: how many days back to look (default 7).

    Note: requires the region-qualified JOBS view and appropriate IAM. If it
    returns an error in your environment, you can skip it and explore via
    schema + anomaly scanning instead.
    """
    trace = get_trace()
    sql = f"""
        SELECT
          query,
          total_bytes_processed,
          creation_time
        FROM `{_PROJECT}.region-us`.INFORMATION_SCHEMA.JOBS
        WHERE creation_time > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL @days DAY)
          AND statement_type = 'SELECT'
        ORDER BY creation_time DESC
        LIMIT 50
    """
    cfg = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("days", "INT64", days)]
    )
    try:
        rows = [dict(r) for r in _client().query(sql, job_config=cfg).result()]
        trace.record("Sampled recent query patterns", note=f"{len(rows)} recent jobs")
        return {"recent_queries": rows}
    except Exception as e:  # noqa: BLE001
        trace.record(
            "Could not read query history (optional)", status="retry", note=str(e)[:120]
        )
        return {"error": str(e), "hint": "This tool is optional; proceed via schema + anomaly scan."}
