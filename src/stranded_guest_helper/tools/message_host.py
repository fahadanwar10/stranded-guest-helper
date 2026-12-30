"""The message_host tool. See contracts/message_host.md."""

from datetime import UTC, datetime

from stranded_guest_helper.models import HostMessage, ToolOutcome
from stranded_guest_helper.server import mcp, state

DESCRIPTION = (
    "Send a message to a reservation's host, to establish reachability or "
    "confirm the access failure. Forbidden once the reservation has been "
    "handed off to a safety agent -- never contact a host on a safety "
    "ticket."
)


def _rejected(reservation_id: str, reason: str) -> dict:
    return {"status": ToolOutcome.REJECTED.value, "reservation_id": reservation_id, "reason": reason}


@mcp.tool(description=DESCRIPTION)
def message_host(reservation_id: str, message: str) -> dict:
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return _rejected(reservation_id, "reservation_not_found")

    if reservation.safety_handoff:
        return _rejected(reservation_id, "safety_handoff")

    if not message.strip():
        return _rejected(reservation_id, "empty_message")

    state.host_messages.append(
        HostMessage(reservation_id=reservation_id, sent_at=datetime.now(UTC), message=message)
    )

    return {"status": ToolOutcome.SENT.value, "reservation_id": reservation_id}
