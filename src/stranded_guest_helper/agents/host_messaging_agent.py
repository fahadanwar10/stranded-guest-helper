"""The host-messaging agent. See docs/ticket-handling-rules.md §4.4 and
specs/002-ticket-handling-agents/contracts/agent-allowlists.md.

Contacts a reservation's host to establish reachability, for tickets that
need it to settle the §3 qualification gate.
"""

from __future__ import annotations

from typing import Any

from anthropic import AsyncAnthropic

from stranded_guest_helper.agents.allowlists import build_tools_for
from stranded_guest_helper.agents.openrouter_runner import run_via_openrouter
from stranded_guest_helper.models import AgentRole

# Imported for their register_derived_tool(...) side effect at import time.
from stranded_guest_helper.agents.derived_tools import (  # noqa: F401
    read_host_thread as _read_host_thread,
)
from stranded_guest_helper.agents.derived_tools import (  # noqa: F401
    record_host_response as _record_host_response,
)

MODEL = "claude-opus-5"

SYSTEM_PROMPT = """\
You are the host-messaging agent for the Lisbon stranded-guest incident of 16 November 2026.

For the reservation you are given, call read_host_thread first. Then send a message via
message_host asking whether the host is reachable and can confirm the access failure. Finally
call record_host_response with whatever you observe -- if nothing has come back by the time you
finish, record host_responded as false; that is itself a valid, final answer for this batch, not
something to wait on.
"""


async def run_host_messaging(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    client = AsyncAnthropic()
    tools = build_tools_for(AgentRole.HOST_MESSAGING, booking_tools)
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        tools=tools,
        messages=[{"role": "user", "content": f"Contact the host for reservation {reservation_id}."}],
    )
    async for _message in runner:
        pass


async def run_host_messaging_via_openrouter(
    reservation_id: str, booking_tools: dict[str, Any]
) -> None:
    """Same agent, same SYSTEM_PROMPT, same allowlisted tools -- driven through
    OpenRouter instead of the Anthropic API directly (003-ticket-run-report).
    """
    tools = build_tools_for(AgentRole.HOST_MESSAGING, booking_tools)
    await run_via_openrouter(
        system_prompt=SYSTEM_PROMPT,
        tools=tools,
        user_message=f"Contact the host for reservation {reservation_id}.",
    )
