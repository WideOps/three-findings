"""
Run the agent once against your dataset.

    python -m agent.run

Optional:
    python -m agent.run --debate   # spawn a skeptic to challenge the finding

This uses ADK's in-memory runner for a single turn: we hand the agent one
instruction ("go investigate") and let it drive the tools itself. For the web
UI and step-by-step inspection, run `adk web` from the repo root instead.
"""

from __future__ import annotations

import argparse
import asyncio

from google.adk.runners import InMemoryRunner
from google.genai import types

from agent.main import root_agent
from agent.audit.trace import get_trace, reset_trace
from agent.debate import challenge

KICKOFF = (
    "Investigate the dataset and surface the single most important finding for a "
    "human. Work through your loop: orient, pick a thread, read schemas, form one "
    "hypothesis, try to disprove it, then post exactly one finding."
)


async def _run() -> None:
    runner = InMemoryRunner(agent=root_agent)
    session = await runner.session_service.create_session(
        app_name=root_agent.name, user_id="scaffold"
    )
    content = types.Content(role="user", parts=[types.Part(text=KICKOFF)])
    async for event in runner.run_async(
        user_id="scaffold", session_id=session.id, new_message=content
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    print(part.text, end="", flush=True)
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the autonomous data agent once.")
    parser.add_argument(
        "--debate",
        action="store_true",
        help="Spawn a skeptic agent to challenge the finding before you trust it.",
    )
    args = parser.parse_args()

    reset_trace()
    asyncio.run(_run())

    if args.debate:
        print("\n--- skeptic ---")
        challenge(get_trace())


if __name__ == "__main__":
    main()
