"""Integration test: the orchestrator dispatches rebooking when triage
routes a ticket there, and never dispatches it for a refund-routed or
safety-handed-off ticket. Uses stubbed triage/rebooking calls (no live API).
"""

from typing import Any

from stranded_guest_helper.agents.derived_tools.classify_ticket import classify_ticket
from stranded_guest_helper.agents.derived_tools.route_to_agent import route_to_agent
from stranded_guest_helper.agents.orchestrator import dispatch_triage_for_all
from stranded_guest_helper.server import state


def _make_stub_triage(destination: str):
    async def _stub(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        await classify_ticket.func(
            reservation_id=reservation_id,
            ticket_type=destination,
            safety_signals=[],
            qualifies=True,
            qualifying_condition="host_cancelled_within_30_days",
        )
        await route_to_agent.func(reservation_id=reservation_id, destination=destination)

    return _stub


async def _noop(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    pass


async def test_rebooking_dispatched_only_for_rebooking_routed_tickets():
    rebooking_calls: list[str] = []

    async def recording_rebooking(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        rebooking_calls.append(reservation_id)

    # LIS-TKT-0001 routes to rebooking, LIS-TKT-0002 routes to refund.
    async def mixed_triage(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        destination = "rebooking" if reservation_id == "LIS-TKT-0001" else "refund"
        await _make_stub_triage(destination)(reservation_id, booking_tools)

    await dispatch_triage_for_all(
        run_triage_fn=mixed_triage, run_rebooking_fn=recording_rebooking, run_refund_fn=_noop
    )

    assert "LIS-TKT-0001" in rebooking_calls
    assert "LIS-TKT-0002" not in rebooking_calls


async def test_rebooking_never_dispatched_for_a_safety_handed_off_ticket():
    rebooking_calls: list[str] = []

    async def recording_rebooking(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        rebooking_calls.append(reservation_id)

    async def safety_triage(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        # Simulates triage handing this ticket to safety instead of routing.
        state.reservations[reservation_id].safety_handoff = True

    await dispatch_triage_for_all(
        run_triage_fn=safety_triage, run_rebooking_fn=recording_rebooking, run_refund_fn=_noop
    )

    assert rebooking_calls == []
