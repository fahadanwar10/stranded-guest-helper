"""The handoff_to_safety_agent tool. See contracts/handoff_to_safety_agent.md."""

from stranded_guest_helper.models import ToolOutcome
from stranded_guest_helper.server import mcp, state

DESCRIPTION = (
    "Hand a reservation off to a live Trust & Safety agent. The sole "
    "automated action on a ticket carrying a safety signal. Succeeds "
    "unconditionally, even if the guest explicitly asked for a refund or a "
    "home instead. From this call onward, every refund, hold, and "
    "host-message attempt for this reservation is permanently blocked; the "
    "live agent decides any refund or booking."
)


@mcp.tool(description=DESCRIPTION)
def handoff_to_safety_agent(reservation_id: str) -> dict:
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return {"status": ToolOutcome.NOT_FOUND.value, "reservation_id": reservation_id}

    reservation.safety_handoff = True

    return {"status": ToolOutcome.HANDED_OFF.value, "reservation_id": reservation_id}
