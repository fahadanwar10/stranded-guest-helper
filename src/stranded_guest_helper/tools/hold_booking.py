"""The hold_booking tool. See contracts/hold_booking.md."""

from stranded_guest_helper.models import ListingStatus, RemedyState, ToolOutcome
from stranded_guest_helper.server import mcp, state
from stranded_guest_helper.tools._comparability import is_comparable

DESCRIPTION = (
    "Hold a specific open listing against a reservation. Terminal action: "
    "re-checks every comparability test at the moment of the hold, fails if "
    "the listing is no longer available, and marks it unavailable to every "
    "other reservation on success. Never call this on a safety ticket -- "
    "call handoff_to_safety_agent first for any ticket carrying a safety "
    "signal, and never call this tool for a reservation that has already "
    "been handed off to the safety agent. Also forbidden if the "
    "reservation already has a refund."
)


def _rejected(reservation_id: str, listing_id: str, reason: str) -> dict:
    return {
        "status": ToolOutcome.REJECTED.value,
        "reservation_id": reservation_id,
        "listing_id": listing_id,
        "reason": reason,
    }


@mcp.tool(description=DESCRIPTION)
def hold_booking(reservation_id: str, listing_id: str) -> dict:
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return _rejected(reservation_id, listing_id, "reservation_not_found")

    listing = state.get_listing(listing_id)
    if listing is None:
        return _rejected(reservation_id, listing_id, "listing_not_found")

    if reservation.safety_handoff:
        return _rejected(reservation_id, listing_id, "safety_handoff")

    if reservation.remedy_state is not RemedyState.NONE:
        return _rejected(reservation_id, listing_id, "already_has_remedy")

    if listing.status is not ListingStatus.AVAILABLE:
        return _rejected(reservation_id, listing_id, "listing_unavailable")

    if not is_comparable(reservation, listing):
        return _rejected(reservation_id, listing_id, "not_comparable")

    listing.status = ListingStatus.ON_HOLD
    reservation.remedy_state = RemedyState.HELD
    reservation.held_listing_id = listing_id

    return {
        "status": ToolOutcome.HELD.value,
        "reservation_id": reservation_id,
        "listing_id": listing_id,
        "nightly_price": str(listing.nightly_price),
    }
