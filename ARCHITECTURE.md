# Architecture

This scaffold is **one agent**. The talk is about a **swarm**. This document is
the bridge — it shows you what the scaffold does and exactly where to extend it
toward what's in the talk.

## What the scaffold does

```
  BigQuery                  data_sentinel  (one LlmAgent)              Output
  ────────                  ───────────────────────────              ──────
  tables       ──┐          1. orient    (list_tables,                Slack
  schemas        ├────────►    recent_query_patterns)        ┌──────► (or stdout)
  query history ─┘          2. read      (describe_table)    │
                            3. hypothesize                   │
                            4. validate  (run_query, with    │
                               a hard cost ceiling)          │
                            5. self-correct on errors        │
                            6. post one finding ─────────────┘
                                  │
                                  └── carries its full audit trail
```

The agent reads the warehouse's own metadata to decide what to investigate, so
nobody has to hand it a question. Every tool call is logged to an audit trace,
and the trace ships with the finding — because, per production fire #3, a
finding nobody can audit is a finding nobody trusts.

## The three production fires, in the code

The talk's three hard lessons are baked into specific files so you can see the
fixes, not just hear about them:

1. **Cost explosion** → `agent/tools/bigquery_query.py`. Dry-run estimate +
   `maximum_bytes_billed` hard backstop. The agent physically cannot exceed the
   ceiling. In production, also move the workload onto a **BigQuery slot
   reservation** with a cap — capacity pricing instead of on-demand for an
   autonomous workload.

2. **Retry storm** → the scaffold retries at the single-agent level (the model
   reads an error and fixes its query). At swarm scale this is not enough; you
   need **fleet-level** backoff and circuit breakers so 200 agents hitting one
   failing endpoint is treated as one problem. See extension point 2.

3. **Trust gap** → `agent/audit/trace.py`. The reasoning trace is a first-class
   output, rendered under every finding. This is the single most important idea
   to carry into your own build.

## Extension points (scaffold → swarm)

### 1. From one agent to many (the swarm)
Right now `run.py` runs `data_sentinel` once. To build the swarm from the talk,
split the single agent into three roles and run generators in parallel:
- **Hypothesis generators** — many, each scanning a different table/angle.
- **Validators** — take each candidate hypothesis and try to kill it.
- **Rankers** — score survivors.

ADK supports this directly: use **workflow agents** (Parallel for the
generators, Sequential for the validate→rank pipeline) or the **Task API** for
agent-to-agent delegation. `agent/debate.py` is a one-step preview of the
validator idea.

### 2. Ranking (the hard half)
The talk's claim: generation is easy, ranking is everything — 400 findings, 397
noise. Implement the four dimensions as a scoring function over candidate
findings:
- **confidence** — statistical support for the finding
- **business impact** — weight by revenue/volume, pulled from BigQuery
- **novelty** — penalize repeats; keep a memory of past findings
- **actionability** — can a human do something about it?

```python
# TODO: production teams extend here.
def rank(finding) -> float:
    return (w1 * finding.confidence
            + w2 * finding.business_impact
            + w3 * finding.novelty
            + w4 * finding.actionability)
```

### 3. Fleet-level resilience
Wrap external/tool calls with shared circuit breakers and fleet-aware backoff.
In production, run on **Vertex AI Agent Engine**, which handles orchestration
and backoff at the fleet level rather than per-agent.

### 4. Persistent memory
The scaffold's trace is in-memory and per-run. For novelty scoring and for a
real audit history, persist traces and findings (BigQuery table or Cloud
Logging, keyed by run_id) and give the agents **session memory** (ADK Agent
Engine Sessions / Memory Bank).

### 5. The inbox
The scaffold posts to Slack. The talk's inbox — triage surface, confidence
scores, "challenge this finding," archive of the 397 — is a UI on top of the
findings store. Deliberately not included here; it's the showcase, not the
pattern.

## Deploying for real
- Run the agent on **Cloud Run** (per-request) or **Agent Engine** (managed,
  long-running).
- Use a dedicated service account with read-only BigQuery access scoped to the
  datasets it's allowed to see.
- Put the swarm workload on a **slot reservation** with a hard cap.
- Expose tools as **MCP** servers if you want them reusable across agents —
  Google ships managed MCP servers for BigQuery.
