"""The deterministic batch orchestrator.

Not an LLM: it iterates the ticket set and dispatches each agent in turn,
enforcing the safety-handoff lockout (spec FR-013) independently of any
agent's own restraint. See specs/002-ticket-handling-agents/research.md
decision 4.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from stranded_guest_helper.agents.host_messaging_agent import run_host_messaging
from stranded_guest_helper.agents.mcp_bridge import McpBridge
from stranded_guest_helper.agents.rebooking_agent import run_rebooking
from stranded_guest_helper.agents.refund_agent import run_refund
from stranded_guest_helper.agents.triage_agent import run_triage
from stranded_guest_helper.models import AgentRole, Reservation
from stranded_guest_helper.server import state

AgentRunner = Callable[[str, dict[str, Any]], Awaitable[None]]


def _needs_host_contact(reservation: Reservation) -> bool:
    """True if host_cancelled_at doesn't by itself settle qualification
    (rules doc §3): absent, or not within the 30 days before check-in.
    """
    if reservation.host_cancelled_at is None:
        return True
    days_before_check_in = (reservation.check_in_date - reservation.host_cancelled_at.date()).days
    return not (0 <= days_before_check_in <= 30)


async def dispatch_triage_for_all(
    run_triage_fn: AgentRunner = run_triage,
    run_rebooking_fn: AgentRunner = run_rebooking,
    run_refund_fn: AgentRunner = run_refund,
    run_host_messaging_fn: AgentRunner = run_host_messaging,
) -> None:
    """For every reservation not already handed off to safety: if it needs
    host contact to settle qualification, dispatch host-messaging first
    (so classify_ticket has a HostContactRecord to read), then run triage
    and dispatch whichever agent its RoutingDecision names -- including a
    rebooking ticket the rebooking agent itself escalates to refund.

    All four runner functions are injectable so tests can exercise this
    dispatch loop with stubs that never call the real API (quickstart.md
    fast suite).
    """
    async with McpBridge(state) as bridge:
        for reservation_id, reservation in list(state.reservations.items()):
            if reservation.safety_handoff:
                continue

            if _needs_host_contact(reservation):
                await run_host_messaging_fn(reservation_id, bridge.booking_tools)
                if reservation.safety_handoff:
                    continue

            await run_triage_fn(reservation_id, bridge.booking_tools)

            if reservation.safety_handoff:
                # Triage itself just handed this one off -- no further
                # dispatch, per spec FR-013.
                continue

            routing = state.get_routing_decision(reservation_id)
            if routing is None:
                continue

            if routing.destination is AgentRole.REBOOKING:
                await run_rebooking_fn(reservation_id, bridge.booking_tools)
                # The rebooking agent may have escalated to refund itself
                # (escalate_to_refund overwrites the RoutingDecision).
                routing = state.get_routing_decision(reservation_id)

            if routing is not None and routing.destination is AgentRole.REFUND:
                await run_refund_fn(reservation_id, bridge.booking_tools)
