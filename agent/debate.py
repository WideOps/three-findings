"""
The skeptic. (This is the --debate surprise.)

Production fire #3 in the talk was about trust: analysts didn't believe the
agent until it showed its work AND could defend its conclusions. This is a tiny
nod to that. A second agent reads the first one's trace and tries to poke holes
in it — "did you control for the confounder? is the sample big enough?" — the
way a good colleague would before you act on a finding.

It's about 40 lines. It exists to reward anyone who actually reads the code.
A real version would loop: skeptic challenges, analyst re-runs, repeat until the
skeptic is satisfied or concedes. That loop is the natural next extension —
see ARCHITECTURE.md.
"""

from __future__ import annotations

import asyncio

from google.adk import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

from agent.main import MODEL
from agent.audit.trace import Trace

_skeptic = Agent(
    name="skeptic",
    model=MODEL,
    description="A skeptical senior analyst who challenges findings before anyone acts on them.",
    instruction=(
        "You are a sharp, fair senior analyst. You will be shown another agent's "
        "investigation trace and its finding. Your job is to challenge it the way a "
        "good colleague would: name the strongest alternative explanation it did not "
        "rule out, question whether the evidence is sufficient, and point at any "
        "leap in the reasoning. Be specific and brief. If the finding is genuinely "
        "solid, say so and explain why. Do not invent data; reason only from the trace."
    ),
)


async def _ask(trace_md: str) -> None:
    runner = InMemoryRunner(agent=_skeptic)
    session = await runner.session_service.create_session(
        app_name=_skeptic.name, user_id="scaffold"
    )
    prompt = f"Here is the investigation trace:\n\n{trace_md}\n\nChallenge it."
    content = types.Content(role="user", parts=[types.Part(text=prompt)])
    async for event in runner.run_async(
        user_id="scaffold", session_id=session.id, new_message=content
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    print(part.text, end="", flush=True)
    print()


def challenge(trace: Trace) -> None:
    asyncio.run(_ask(trace.as_markdown()))
