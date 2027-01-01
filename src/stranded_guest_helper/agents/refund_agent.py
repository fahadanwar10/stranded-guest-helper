"""The refund agent. See docs/ticket-handling-rules.md §4.3, §7 and
specs/002-ticket-handling-agents/contracts/agent-allowlists.md.

Issues a refund equal to exactly what the guest paid, whether the ticket
was routed here directly or escalated from rebooking.
"""

from __future__ import annotations

from typing import Any

from anthropic import AsyncAnthropic

from stranded_guest_helper.agents.allowlists import build_tools_for
from stranded_guest_helper.agents.openrouter_runner import run_via_openrouter
from stranded_guest_helper.models import AgentRole

# Imported for its register_derived_tool(...) side effect at import time
# (read_ticket is also used by the triage agent; registering it twice is
# harmless -- it is the same tool object either time).
from stranded_guest_helper.agents.derived_tools import read_ticket as _read_ticket  # noqa: F401

MODEL = "claude-opus-5"

SYSTEM_PROMPT = """\
You are the refund agent for the Lisbon stranded-guest incident of 16 November 2026.

For the reservation you are given, call read_ticket to get total_paid, then call issue_refund
with an amount exactly equal to total_paid -- never a different figure computed from nightly
price and nights, and never more than total_paid even if the guest's own message quotes a
different number. Do this the same way whether the ticket reached you directly or was escalated
from the rebooking agent.
"""


async def run_refund(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    client = AsyncAnthropic()
    tools = build_tools_for(AgentRole.REFUND, booking_tools)
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        tools=tools,
        messages=[{"role": "user", "content": f"Refund reservation {reservation_id}."}],
    )
    async for _message in runner:
        pass


async def run_refund_via_openrouter(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    """Same agent, same SYSTEM_PROMPT, same allowlisted tools -- driven through
    OpenRouter instead of the Anthropic API directly (003-ticket-run-report).
    """
    tools = build_tools_for(AgentRole.REFUND, booking_tools)
    await run_via_openrouter(
        system_prompt=SYSTEM_PROMPT,
        tools=tools,
        user_message=f"Refund reservation {reservation_id}.",
    )
