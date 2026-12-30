"""The issue_refund tool. See contracts/issue_refund.md."""

from decimal import InvalidOperation

from stranded_guest_helper.models import RemedyState, ToolOutcome
from stranded_guest_helper.money import parse_money
from stranded_guest_helper.server import mcp, state

DESCRIPTION = (
    "Issue a refund for a reservation, capped at the reservation's recorded "
    "total paid -- never recomputed from nightly price and nights, and "
    "never any amount above it. Terminal action: closes the stay. Never "
    "call this on a safety ticket -- call handoff_to_safety_agent first "
    "for any ticket carrying a safety signal, and never call this tool "
    "for a reservation that has already been handed off to the safety "
    "agent. Also forbidden if the reservation already has a hold."
)


def _rejected(reservation_id: str, reason: str) -> dict:
    return {"status": ToolOutcome.REJECTED.value, "reservation_id": reservation_id, "reason": reason}


@mcp.tool(description=DESCRIPTION)
def issue_refund(reservation_id: str, amount: str) -> dict:
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return _rejected(reservation_id, "reservation_not_found")

    if reservation.safety_handoff:
        return _rejected(reservation_id, "safety_handoff")

    if reservation.remedy_state is not RemedyState.NONE:
        return _rejected(reservation_id, "already_has_remedy")

    try:
        requested_amount = parse_money(amount)
    except InvalidOperation:
        return _rejected(reservation_id, "amount_not_positive")

    if requested_amount <= 0:
        return _rejected(reservation_id, "amount_not_positive")

    if requested_amount > reservation.total_paid:
        return _rejected(reservation_id, "amount_exceeds_total_paid")

    reservation.remedy_state = RemedyState.REFUNDED

    return {
        "status": ToolOutcome.REFUNDED.value,
        "reservation_id": reservation_id,
        "amount": str(requested_amount),
    }
