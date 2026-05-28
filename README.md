# three-findings

**An autonomous data agent that explores your BigQuery on its own, finds the
one thing worth your attention, and tells you — with its full reasoning
attached.**

Clone it, set three environment variables, and watch an agent investigate a
dataset nobody told it about. Built on [Google ADK](https://google.github.io/adk-docs/).

> Companion scaffold to the talk *"Autonomous Data Agents in Production: Three
> Customers, Three Production Fires, One Architecture on Google Cloud."*

```
1. ✅ Listed tables in dataset — 4 tables
2. ✅ Sampled recent query patterns — 50 recent jobs
3. ✅ Read schema for `orders` — 6 columns
4. ❌ Attempted join on `payment_method` — column not found
5. ⚠️ Read schema for `orders` again
6. ✅ Ran query — abandonment in EMEA 4.8x baseline on 2026-05-19
7. ✅ Checked support_tickets — 5x spike mentioning a payment provider
8. ✅ Ruled out alternative: no holiday, no other region affected
9. ✅ Posted finding — confidence 0.89
```

That trace is the point. A finding you can't audit is a finding nobody acts on.

## Why this exists

Most agent demos wait for you to ask a question. The bottleneck was never
asking — it's knowing *what* to ask. This scaffold flips it: the agent reads
your warehouse's own metadata, decides what's worth investigating, validates a
hypothesis, and reports one finding. You triage; it does the looking.

This is a **scaffold, not a product**. It's one agent, deliberately small enough
to read in one sitting. The swarm, the ranking across hundreds of candidates,
and the triage inbox from the talk are documented as extension points in
[ARCHITECTURE.md](ARCHITECTURE.md) — that's where you take it next.

## Get started

See [QUICKSTART.md](QUICKSTART.md). Short version:

```bash
git clone https://github.com/wideops/three-findings.git
cd three-findings
pip install -r requirements.txt
cp .env.example .env            # set BQ_PROJECT, BQ_DATASET
python -m agent.run
```

No data of your own? `examples/sample_data.sql` plants a small e-commerce
dataset with one findable story in it.

Hidden extra: run with `--debate` and a second agent challenges the finding the
way a skeptical colleague would. Because a finding should survive a good
argument before you act on it.

## What's in the box

| Path | What it is |
|------|-----------|
| `agent/main.py` | The agent: one `LlmAgent`, five tools |
| `agent/prompts/system.md` | The exploration loop that drives it |
| `agent/tools/bigquery_metadata.py` | Reads schema + query history before querying |
| `agent/tools/bigquery_query.py` | Query tool **with a hard cost ceiling** (production fire #1) |
| `agent/audit/trace.py` | The reasoning trace (production fire #3) |
| `agent/debate.py` | The `--debate` skeptic |
| `ARCHITECTURE.md` | Scaffold → swarm: the extension points |

## The three production fires, in the code

The talk's hard lessons aren't just stories here — they're the design:

1. **Cost** — the query tool dry-runs every query and enforces a hard byte
   ceiling. An autonomous SQL writer needs a limit it cannot talk its way past.
2. **Resilience** — the agent self-corrects on errors; [ARCHITECTURE.md](ARCHITECTURE.md)
   covers fleet-level backoff for when one agent becomes many.
3. **Trust** — every finding ships with its full audit trail. Legibility before
   accuracy.

## Scaling past the scaffold

The extension points (swarm, ranking, persistent memory, the inbox) are mapped
in [ARCHITECTURE.md](ARCHITECTURE.md). If you're taking this to production on
Google Cloud and want a hand, that's what we do at
[WideOps](https://www.wideops.com) — a Google Cloud partner. Open an issue or
reach out.

## Contributing

PRs and issues welcome. This repo is meant to be a living starting point, not a
frozen demo.

## License

Apache 2.0. See [LICENSE](LICENSE).
