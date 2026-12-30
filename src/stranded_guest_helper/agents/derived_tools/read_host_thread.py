"""The read_host_thread derived tool. See contracts/read_host_thread.md."""

from __future__ import annotations

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import ToolOutcome
from stranded_guest_helper.server import state


@beta_async_tool
async def read_host_thread(reservation_id: str) -> str:
    """Read what is already known about this reservation's host contact --
    any prior message sent and whether the host has replied.

    Args:
        reservation_id: The reservation whose host thread to read.
    """
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return as_tool_result({"status": ToolOutcome.NOT_FOUND.value, "reservation_id": reservation_id})

    prior_contact = state.latest_host_contact(reservation_id)
    prior_contact_dict = None
    if prior_contact is not None:
        prior_contact_dict = {
            "contacted_at": prior_contact.contacted_at.isoformat(),
            "host_responded": prior_contact.host_responded,
            "responded_at": (
                prior_contact.responded_at.isoformat() if prior_contact.responded_at else None
            ),
        }

    return as_tool_result(
        {
            "status": ToolOutcome.FOUND.value,
            "reservation_id": reservation_id,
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
            "prior_contact": prior_contact_dict,
        }
    )


register_derived_tool("read_host_thread", read_host_thread)
