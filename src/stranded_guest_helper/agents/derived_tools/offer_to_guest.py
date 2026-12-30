"""The offer_to_guest derived tool. See contracts/offer_to_guest.md."""

from __future__ import annotations

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import ToolOutcome
from stranded_guest_helper.server import state


@beta_async_tool
async def offer_to_guest(reservation_id: str, listing_id: str) -> str:
    """Record that a comparable listing has been offered to the guest,
    before holding it.

    Args:
        reservation_id: The reservation the offer is for.
        listing_id: The listing being offered.
    """
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return as_tool_result(
            {
                "status": ToolOutcome.REJECTED.value,
                "reservation_id": reservation_id,
                "listing_id": listing_id,
                "reason": "reservation_not_found",
            }
        )

    state.offers.add((reservation_id, listing_id))

    return as_tool_result(
        {"status": "offered", "reservation_id": reservation_id, "listing_id": listing_id}
    )


register_derived_tool("offer_to_guest", offer_to_guest)
