"""Integration test: the orchestrator dispatches triage per reservation.

Uses a stubbed triage call (no live API), per quickstart.md's fast-suite
description. See spec.md User Story 1 and FR-013 (never dispatching an
already-safety-handed-off ticket).
"""

from typing import Any

from stranded_guest_helper.agents.derived_tools.classify_ticket import classify_ticket
from stranded_guest_helper.agents.derived_tools.route_to_agent import route_to_agent
from stranded_guest_helper.agents.orchestrator import dispatch_triage_for_all
from stranded_guest_helper.server import state


async def _stub_triage(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    """Simulates triage's own actions without any model call: classify
    every ticket it is given as a qualifying rebooking ticket, then route.
    """
    await classify_ticket.func(
        reservation_id=reservation_id,
        ticket_type="rebooking",
        safety_signals=[],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )
    await route_to_agent.func(reservation_id=reservation_id, destination="rebooking")


async def _noop_rebooking(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    pass


async def test_dispatches_triage_for_every_non_handed_off_reservation():
    await dispatch_triage_for_all(run_triage_fn=_stub_triage, run_rebooking_fn=_noop_rebooking)

    for reservation_id in state.reservations:
        classification = state.get_classification(reservation_id)
        routing = state.get_routing_decision(reservation_id)
        assert classification is not None
        assert classification.ticket_type.value == "rebooking"
        assert routing is not None
        assert routing.destination.value == "rebooking"


async def test_never_dispatches_triage_for_an_already_handed_off_reservation():
    state.reservations["LIS-TKT-0007"].safety_handoff = True
    calls: list[str] = []

    async def recording_stub(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        calls.append(reservation_id)
        await _stub_triage(reservation_id, booking_tools)

    await dispatch_triage_for_all(run_triage_fn=recording_stub, run_rebooking_fn=_noop_rebooking)

    assert "LIS-TKT-0007" not in calls
    assert state.get_classification("LIS-TKT-0007") is None
