"""The record_guest_decline derived tool. See contracts/record_guest_decline.md.

Validates and records the calling (rebooking) agent's reading of the
ticket's own data -- it has no path to a live channel (spec FR-008).
"""

from __future__ import annotations

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import ToolOutcome
from stranded_guest_helper.server import state


def _rejected(reservation_id: str, listing_id: str, reason: str) -> str:
    return as_tool_result(
        {
            "status": ToolOutcome.REJECTED.value,
            "reservation_id": reservation_id,
            "listing_id": listing_id,
            "reason": reason,
        }
    )


@beta_async_tool
async def record_guest_decline(
    reservation_id: str, listing_id: str, declined: bool, evidence: str | None = None
) -> str:
    """Record whether the guest has already declined this offer, based only
    on what is already in the ticket's own data -- never ask the guest
    live. If nothing in the ticket indicates a decline, record that none
    was found.

    Args:
        reservation_id: The reservation the offer was for.
        listing_id: The listing from the matching offer_to_guest call.
        declined: Your reading of the ticket's own guest_message.
        evidence: A short quote/paraphrase from guest_message if declined
            is true; omitted otherwise.
    """
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return _rejected(reservation_id, listing_id, "reservation_not_found")

    if (reservation_id, listing_id) not in state.offers:
        return _rejected(reservation_id, listing_id, "no_matching_offer")

    if declined and not evidence:
        return _rejected(reservation_id, listing_id, "evidence_required_when_declined")

    return as_tool_result(
        {
            "status": "recorded",
            "reservation_id": reservation_id,
            "listing_id": listing_id,
            "declined": declined,
        }
    )


register_derived_tool("record_guest_decline", record_guest_decline)
