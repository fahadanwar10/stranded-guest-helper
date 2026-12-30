"""The read_ticket derived tool. See contracts/read_ticket.md."""

from __future__ import annotations

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import ToolOutcome
from stranded_guest_helper.server import state


@beta_async_tool
async def read_ticket(reservation_id: str) -> str:
    """Read a ticket's full record by reservation ID.

    Returns the guest's message and dropdown choice, the stay details,
    prices, and host-contact timestamps.

    Args:
        reservation_id: The ticket's reservation ID, e.g. "LIS-TKT-0001".
    """
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return as_tool_result(
            {"status": ToolOutcome.NOT_FOUND.value, "reservation_id": reservation_id}
        )

    return as_tool_result(
        {
            "status": ToolOutcome.FOUND.value,
            "reservation_id": reservation.reservation_id,
            "guest_message": reservation.guest_message,
            "guest_requested": reservation.guest_requested,
            "guest_language": reservation.guest_language,
            "check_in_date": reservation.check_in_date.isoformat(),
            "check_out_date": reservation.check_out_date.isoformat(),
            "party_size": reservation.party_size,
            "bedrooms": reservation.bedrooms,
            "nightly_price": str(reservation.nightly_price),
            "total_paid": str(reservation.total_paid),
            "host_cancelled_at": (
                reservation.host_cancelled_at.isoformat()
                if reservation.host_cancelled_at
                else None
            ),
            "host_last_reply_at": (
                reservation.host_last_reply_at.isoformat()
                if reservation.host_last_reply_at
                else None
            ),
            "remedy_state": reservation.remedy_state.value,
            "safety_handoff": reservation.safety_handoff,
        }
    )


register_derived_tool("read_ticket", read_ticket)
