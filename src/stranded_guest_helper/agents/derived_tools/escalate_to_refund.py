"""The escalate_to_refund derived tool. See contracts/escalate_to_refund.md."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import AgentRole, RoutingDecision, ToolOutcome
from stranded_guest_helper.server import state


@beta_async_tool
async def escalate_to_refund(
    reservation_id: str, reason: Literal["no_comparable_listing", "guest_declined"]
) -> str:
    """Hand this ticket to the refund agent -- call this when no open
    listing passes every comparability test, or when the guest has already
    declined rebooking. Do not call issue_refund yourself; you are not
    allowed to.

    Args:
        reservation_id: The ticket's reservation ID.
        reason: "no_comparable_listing" or "guest_declined".
    """
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return as_tool_result(
            {
                "status": ToolOutcome.REJECTED.value,
                "reservation_id": reservation_id,
                "reason": "reservation_not_found",
            }
        )

    state.routing_decisions[reservation_id] = RoutingDecision(
        reservation_id=reservation_id,
        destination=AgentRole.REFUND,
        decided_at=datetime.now(UTC),
        reason=reason,
    )

    return as_tool_result(
        {"status": "escalated", "reservation_id": reservation_id, "reason": reason}
    )


register_derived_tool("escalate_to_refund", escalate_to_refund)
