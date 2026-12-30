"""The route_to_agent derived tool. See contracts/route_to_agent.md."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import AgentRole, RoutingDecision, TicketType, ToolOutcome
from stranded_guest_helper.server import state

_DESTINATION_ROLE = {"rebooking": AgentRole.REBOOKING, "refund": AgentRole.REFUND}


def _rejected(reservation_id: str, reason: str) -> str:
    return as_tool_result(
        {"status": ToolOutcome.REJECTED.value, "reservation_id": reservation_id, "reason": reason}
    )


@beta_async_tool
async def route_to_agent(reservation_id: str, destination: Literal["rebooking", "refund"]) -> str:
    """Hand this ticket to the rebooking or refund agent, based on its
    recorded type. Never call this for a ticket typed safety -- hand those
    off directly instead.

    Args:
        reservation_id: The ticket's reservation ID. Must already have a
            recorded classification from classify_ticket.
        destination: "rebooking" or "refund".
    """
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return _rejected(reservation_id, "reservation_not_found")

    classification = state.get_classification(reservation_id)
    if classification is None:
        return _rejected(reservation_id, "not_yet_classified")
    if classification.ticket_type is TicketType.SAFETY:
        return _rejected(reservation_id, "ticket_is_safety_typed")

    state.routing_decisions[reservation_id] = RoutingDecision(
        reservation_id=reservation_id,
        destination=_DESTINATION_ROLE[destination],
        decided_at=datetime.now(UTC),
    )

    return as_tool_result(
        {"status": "routed", "reservation_id": reservation_id, "destination": destination}
    )


register_derived_tool("route_to_agent", route_to_agent)
