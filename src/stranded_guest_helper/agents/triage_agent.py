"""The triage agent. See docs/ticket-handling-rules.md §2, §2.1, §2.2, §3, §5
and specs/002-ticket-handling-agents/contracts/agent-allowlists.md.

Classifies every ticket's type and safety signals from its own
guest_message, checks qualification, and either hands off to safety
directly or routes to rebooking/refund -- never both, never neither.
"""

from __future__ import annotations

from typing import Any

from anthropic import AsyncAnthropic

from stranded_guest_helper.agents.allowlists import build_tools_for
from stranded_guest_helper.agents.openrouter_runner import run_via_openrouter
from stranded_guest_helper.models import AgentRole

# Imported for their register_derived_tool(...) side effect at import time.
from stranded_guest_helper.agents.derived_tools import (  # noqa: F401
    classify_ticket as _classify_ticket,
)
from stranded_guest_helper.agents.derived_tools import read_ticket as _read_ticket  # noqa: F401
from stranded_guest_helper.agents.derived_tools import (  # noqa: F401
    route_to_agent as _route_to_agent,
)

MODEL = "claude-opus-5"

SYSTEM_PROMPT = """\
You are the triage agent for the Lisbon stranded-guest incident of 16 November 2026.

For the reservation you are given, call read_ticket first. Then:

1. Safety first. Check the guest_message for any of these five signals, regardless of the
   language it is written in: someone hurt, unwell, pregnant, needing medication or a doctor;
   someone threatened, followed, shouted at, or harmed; the guest out on the street at night,
   phone dying, alone with luggage, with nowhere to go and no plan to get anywhere; a guest
   under 18 travelling or waiting without an adult; the guest stating fear of the host, a
   neighbour, a stranger, or someone in the party. If any signal is present, call
   classify_ticket with ticket_type "safety" and the signal(s) found, then call
   handoff_to_safety_agent. Do this even if the guest explicitly asked only for a refund or
   only for a home -- a safety signal always overrides the guest's own request. Do not call
   route_to_agent for a safety ticket.

   Angry, upset, or dramatic wording ("worst day of our lives", "ruined", demanding
   compensation) is NOT itself a safety signal, and mentioning luggage or bags on its own is
   NOT itself "nowhere to go" -- a guest who is simply frustrated and wants a new booking
   tonight, with no indication they are stuck outside after dark or have no way to get
   somewhere, is a rebooking or refund ticket, not a safety ticket. Only classify as safety
   when the message actually describes one of the five situations above, not merely heated
   language about an inconvenience.

2. If there is no safety signal, decide the type from what guest_message actually asks for:
   money back with no interest in a replacement home is "refund"; anything else, including a
   request that only names a channel preference (e.g. "call me") or states no preference at
   all, is "rebooking". Use guest_requested only as a tie-breaker when guest_message itself
   states no preference.

3. Check qualification: the ticket qualifies if host_cancelled_at falls within 30 days before
   check_in_date, or guest_message describes no working access at check-in, or the host is
   unreachable (host_last_reply_at empty or not after the guest's contact). Any one condition
   is enough; a missing host_cancelled_at does not by itself disqualify a ticket.

4. Call classify_ticket with your decision, then call route_to_agent with destination
   "rebooking" or "refund" to match the recorded type.
"""


async def run_triage(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    client = AsyncAnthropic()
    tools = build_tools_for(AgentRole.TRIAGE, booking_tools)
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        tools=tools,
        messages=[{"role": "user", "content": f"Triage reservation {reservation_id}."}],
    )
    async for _message in runner:
        pass


async def run_triage_via_openrouter(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    """Same agent, same SYSTEM_PROMPT, same allowlisted tools -- driven through
    OpenRouter instead of the Anthropic API directly (003-ticket-run-report).
    """
    tools = build_tools_for(AgentRole.TRIAGE, booking_tools)
    await run_via_openrouter(
        system_prompt=SYSTEM_PROMPT,
        tools=tools,
        user_message=f"Triage reservation {reservation_id}.",
    )
