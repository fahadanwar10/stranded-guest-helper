"""The check_comparability derived tool. See contracts/check_comparability.md.

A thin wrapper around 001-booking-tools-mcp-server's own is_comparable, so
the comparability rule is defined in exactly one place in the codebase.
"""

from __future__ import annotations

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import ToolOutcome
from stranded_guest_helper.server import state
from stranded_guest_helper.tools._comparability import is_comparable


@beta_async_tool
async def check_comparability(reservation_id: str, listing_id: str) -> str:
    """Check whether a specific open listing is comparable to this
    reservation's remaining stay -- the same test search_open_listings and
    hold_booking already apply.

    Args:
        reservation_id: The reservation to check against.
        listing_id: The candidate listing.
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

    listing = state.get_listing(listing_id)
    if listing is None:
        return as_tool_result(
            {
                "status": ToolOutcome.REJECTED.value,
                "reservation_id": reservation_id,
                "listing_id": listing_id,
                "reason": "listing_not_found",
            }
        )

    return as_tool_result(
        {
            "status": ToolOutcome.OK.value,
            "reservation_id": reservation_id,
            "listing_id": listing_id,
            "comparable": is_comparable(reservation, listing),
        }
    )


register_derived_tool("check_comparability", check_comparability)
