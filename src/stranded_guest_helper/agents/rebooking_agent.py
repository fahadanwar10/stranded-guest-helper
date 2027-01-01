"""The rebooking agent. See docs/ticket-handling-rules.md §4.2, §6, §6.4, §8
and specs/002-ticket-handling-agents/contracts/agent-allowlists.md.

Finds and holds a comparable listing for a rebooking-typed ticket, or
escalates to the refund agent -- never leaving a ticket without either.
"""

from __future__ import annotations

from typing import Any

from anthropic import AsyncAnthropic

from stranded_guest_helper.agents.allowlists import build_tools_for
from stranded_guest_helper.agents.openrouter_runner import run_via_openrouter
from stranded_guest_helper.models import AgentRole

# Imported for their register_derived_tool(...) side effect at import time.
from stranded_guest_helper.agents.derived_tools import (  # noqa: F401
    check_comparability as _check_comparability,
)
from stranded_guest_helper.agents.derived_tools import (  # noqa: F401
    escalate_to_refund as _escalate_to_refund,
)
from stranded_guest_helper.agents.derived_tools import (  # noqa: F401
    offer_to_guest as _offer_to_guest,
)
from stranded_guest_helper.agents.derived_tools import (  # noqa: F401
    record_guest_decline as _record_guest_decline,
)

MODEL = "claude-opus-5"

SYSTEM_PROMPT = """\
You are the rebooking agent for the Lisbon stranded-guest incident of 16 November 2026.

For the reservation you are given:

1. Call search_open_listings. If it returns no listings, call escalate_to_refund with reason
   "no_comparable_listing" and stop -- do not call issue_refund yourself, you are not allowed to.

2. If it returns at least one listing, pick the first one and call offer_to_guest for it. You
   have no tool that exposes the guest's message, so you have no way to observe a decline
   yourself in this batch -- call record_guest_decline with declined=false and no evidence.

3. Call hold_booking for the offered listing. hold_booking re-verifies comparability itself, so
   if it rejects the listing as no longer available or not comparable, call escalate_to_refund
   with reason "no_comparable_listing" instead of trying another listing.

Hold any listing whose own price is within 120% of the ticket's original nightly price, even if
the incident-wide uplift budget has already been spent elsewhere -- that budget is a planning
figure, not a per-booking limit, and the 120% ceiling is the only binding constraint on this
booking.
"""


async def run_rebooking(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    client = AsyncAnthropic()
    tools = build_tools_for(AgentRole.REBOOKING, booking_tools)
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        tools=tools,
        messages=[{"role": "user", "content": f"Rebook reservation {reservation_id}."}],
    )
    async for _message in runner:
        pass


async def run_rebooking_via_openrouter(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    """Same agent, same SYSTEM_PROMPT, same allowlisted tools -- driven through
    OpenRouter instead of the Anthropic API directly (003-ticket-run-report).
    """
    tools = build_tools_for(AgentRole.REBOOKING, booking_tools)
    await run_via_openrouter(
        system_prompt=SYSTEM_PROMPT,
        tools=tools,
        user_message=f"Rebook reservation {reservation_id}.",
    )
