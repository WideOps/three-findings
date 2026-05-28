"""
The output channel.

The agent's whole job ends in one action: post a single finding to Slack, with
its audit trail attached. The trail is the point — see audit/trace.py and
production fire #3 in the talk.

If SLACK_WEBHOOK_URL is not set, this prints the finding to stdout instead, so
the scaffold runs end-to-end with zero external setup. That's deliberate: the
first-run experience should never hit a wall.
"""

from __future__ import annotations

import json
import os
import urllib.request

from agent.audit.trace import get_trace

_WEBHOOK = os.environ.get("SLACK_WEBHOOK_URL")


def post_finding(title: str, summary: str, confidence: float) -> dict:
    """Post the single most important finding from this run to Slack.

    Call this exactly once, at the end, after you have validated your
    hypothesis. Include your confidence honestly — if you could not rule out an
    alternative explanation, say so in the summary and lower the confidence.

    Args:
        title: a one-line headline, e.g. "Checkout abandonment spike in EMEA".
        summary: 2-4 sentences. State the finding, the evidence, and any
            alternative explanation you could not rule out.
        confidence: 0.0-1.0, how strongly the evidence supports the finding.
    """
    trace = get_trace()
    trace.record("Posted finding", note=f"confidence {confidence:.2f}")

    audit = trace.as_markdown()
    text = (
        f"*{title}*  (confidence {confidence:.0%})\n\n"
        f"{summary}\n\n"
        f"*How I got here:*\n{audit}"
    )

    if not _WEBHOOK:
        print("\n" + "=" * 60)
        print("FINDING (SLACK_WEBHOOK_URL not set — printing instead)")
        print("=" * 60)
        print(text)
        print("=" * 60 + "\n")
        return {"delivered": "stdout", "title": title}

    payload = json.dumps({"text": text}).encode("utf-8")
    req = urllib.request.Request(
        _WEBHOOK, data=payload, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            ok = resp.status == 200
        return {"delivered": "slack" if ok else "error", "title": title}
    except Exception as e:  # noqa: BLE001
        trace.record("Slack delivery failed", status="failed", note=str(e)[:120])
        return {"error": str(e)}
