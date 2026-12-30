"""The lookup_reservation tool. See contracts/lookup_reservation.md."""

from stranded_guest_helper.models import ToolOutcome
from stranded_guest_helper.server import mcp, state

DESCRIPTION = (
    "Look up a reservation's stay facts (dates, party size, bedrooms, "
    "prices, and current remedy/safety status) by reservation ID."
)


@mcp.tool(description=DESCRIPTION)
def lookup_reservation(reservation_id: str) -> dict:
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return {"status": ToolOutcome.NOT_FOUND.value, "reservation_id": reservation_id}

    return {
        "status": ToolOutcome.FOUND.value,
        "reservation_id": reservation.reservation_id,
        "check_in_date": reservation.check_in_date.isoformat(),
        "check_out_date": reservation.check_out_date.isoformat(),
        "party_size": reservation.party_size,
        "bedrooms": reservation.bedrooms,
        "nightly_price": str(reservation.nightly_price),
        "total_paid": str(reservation.total_paid),
        "remedy_state": reservation.remedy_state.value,
        "safety_handoff": reservation.safety_handoff,
    }
