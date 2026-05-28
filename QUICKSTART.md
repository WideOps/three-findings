# Quickstart

Goal: one agent investigating your BigQuery and posting a finding, in under
~15 minutes. No Slack required for the first run.

## Prerequisites
- Python 3.11+
- A GCP project with BigQuery, and `gcloud` installed
- Vertex AI access for Gemini (or a Gemini API key — see below)

## 1. Auth
```bash
gcloud auth application-default login
```

## 2. Install
```bash
git clone https://github.com/wideops/three-findings.git
cd three-findings
pip install -r requirements.txt
```

## 3. Configure
```bash
cp .env.example .env
# edit .env: set BQ_PROJECT and BQ_DATASET
export $(grep -v '^#' .env | xargs)   # or use your own env loader
```

If you're using the Gemini API directly rather than Vertex, also set
`GOOGLE_API_KEY`. To use Vertex AI, set
`GOOGLE_GENAI_USE_VERTEXAI=TRUE` and `GOOGLE_CLOUD_PROJECT=$BQ_PROJECT`.

## 4. (Optional) Load the sample data
No data of your own yet? Plant a dataset with one findable story in it:
```bash
bq query --use_legacy_sql=false --project_id=$BQ_PROJECT \
  --dataset_id=$BQ_DATASET < examples/sample_data.sql
```

## 5. Run
```bash
python -m agent.run
```
The agent will explore, narrate its reasoning, and print a finding. If you
loaded the sample data, a good run surfaces the EMEA checkout anomaly.

Want a colleague's-eye-view of the result?
```bash
python -m agent.run --debate
```

Prefer to watch it step through tools visually?
```bash
adk web
```

## 6. (Optional) Post to Slack
Add an incoming webhook URL to `.env` as `SLACK_WEBHOOK_URL` and re-run.
Findings now land in your channel, audit trail included.

## Troubleshooting
- **"Query would scan X GB, exceeding ceiling"** — working as intended. Raise
  `MAX_BYTES_BILLED` in `.env` if your tables are large, or let the agent
  narrow its own query.
- **`recent_query_patterns` errors** — it needs JOBS view access and is
  optional; the agent proceeds without it.
- **Model not found** — check your Vertex/Gemini access and the `MODEL` value.
