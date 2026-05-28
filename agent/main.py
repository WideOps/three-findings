"""
three-findings — an autonomous data agent reference scaffold.

A single LlmAgent that explores a BigQuery dataset on its own, forms one
hypothesis about something worth a human's attention, tries to validate or
kill it, and posts a finding (with a full audit trail) to Slack.

This is a SCAFFOLD, not a product. It demonstrates the pattern from the talk
"Autonomous Data Agents in Production". The swarm, the ranking across many
candidates, and the inbox UI are intentionally left as extension points —
see ARCHITECTURE.md.

Built on Google ADK (Agent Development Kit) Python 2.x.
"""

import os

from google.adk import Agent

from agent.tools.bigquery_metadata import list_tables, describe_table, recent_query_patterns
from agent.tools.bigquery_query import run_query
from agent.tools.slack_notify import post_finding
from agent.audit.trace import get_trace

# The model. gemini-flash-latest tracks the current Flash release; pin to a
# specific version (e.g. "gemini-2.5-flash") if you need reproducible behavior
# for a demo.
MODEL = os.environ.get("MODEL", "gemini-flash-latest")


def _load_instruction() -> str:
    here = os.path.dirname(__file__)
    with open(os.path.join(here, "prompts", "system.md"), encoding="utf-8") as f:
        return f.read()


# The agent. ADK auto-wraps each plain function into a FunctionTool using its
# type hints and docstring, so the docstrings in agent/tools/* are load-bearing
# — the model reads them to decide when to call each tool. Keep them precise.
root_agent = Agent(
    name="data_sentinel",
    model=MODEL,
    description=(
        "An autonomous data analyst that explores a BigQuery dataset, forms a "
        "hypothesis about an anomaly or opportunity, validates it with queries, "
        "and reports a single high-value finding."
    ),
    instruction=_load_instruction(),
    tools=[
        list_tables,
        describe_table,
        recent_query_patterns,
        run_query,
        post_finding,
    ],
)


__all__ = ["root_agent", "get_trace"]
