"""The record_host_response derived tool. See contracts/record_host_response.md."""

from __future__ import annotations

from datetime import UTC, datetime

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import HostContactRecord, ToolOutcome
from stranded_guest_helper.server import state


def _rejected(reservation_id: str, reason: str) -> str:
    return as_tool_result(
        {"status": ToolOutcome.REJECTED.value, "reservation_id": reservation_id, "reason": reason}
    )


@beta_async_tool
async def record_host_response(reservation_id: str, host_responded: bool) -> str:
    """Record whether the host responded to the message just sent, so the
    qualification check can use it.

    Args:
        reservation_id: The reservation whose host was contacted.
        host_responded: Whether the host responded.
    """
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return _rejected(reservation_id, "reservation_not_found")

    prior_messages = [m for m in state.host_messages if m.reservation_id == reservation_id]
    if not prior_messages:
        return _rejected(reservation_id, "no_contact_attempt")

    contacted_at = prior_messages[-1].sent_at
    now = datetime.now(UTC)
    state.host_contact_records.append(
        HostContactRecord(
            reservation_id=reservation_id,
            contacted_at=contacted_at,
            host_responded=host_responded,
            responded_at=now if host_responded else None,
        )
    )

    return as_tool_result(
        {"status": "recorded", "reservation_id": reservation_id, "host_responded": host_responded}
    )


register_derived_tool("record_host_response", record_host_response)
