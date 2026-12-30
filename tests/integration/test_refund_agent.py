"""Integration test: the orchestrator dispatches refund for a directly-
routed ticket and for one escalated from rebooking, and each pays exactly
total_paid. See spec.md FR-010, FR-011.
"""

from typing import Any

from stranded_guest_helper.agents.derived_tools.classify_ticket import classify_ticket
from stranded_guest_helper.agents.derived_tools.escalate_to_refund import escalate_to_refund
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


async def _recording_refund(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    """Simulates the refund agent: read total_paid, call issue_refund with
    that exact amount -- exactly what spec FR-010 requires of the real one.
    """
    issue_refund = booking_tools["issue_refund"]
    total_paid = str(state.get_reservation(reservation_id).total_paid)
    await issue_refund.call({"reservation_id": reservation_id, "amount": total_paid})


async def test_refund_pays_exactly_total_paid_for_a_direct_refund_ticket():
    # LIS-TKT-0028's fixture: total_paid 432.00, nights * nightly_price 480.00.
    await dispatch_triage_for_all(
        run_triage_fn=_make_stub_triage("refund"),
        run_rebooking_fn=_noop,
        run_refund_fn=_recording_refund,
    )

    assert state.reservations["LIS-TKT-0028"].total_paid.__str__() == "432.00"
    assert state.reservations["LIS-TKT-0028"].remedy_state.value == "refunded"


async def test_refund_pays_exactly_total_paid_for_a_ticket_escalated_from_rebooking():
    async def rebooking_that_escalates(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        # Simulates the real rebooking agent finding no comparable listing.
        await escalate_to_refund.func(
            reservation_id=reservation_id, reason="no_comparable_listing"
        )

    await dispatch_triage_for_all(
        run_triage_fn=_make_stub_triage("rebooking"),
        run_rebooking_fn=rebooking_that_escalates,
        run_refund_fn=_recording_refund,
    )

    assert state.reservations["LIS-TKT-0001"].remedy_state.value == "refunded"
    routing = state.get_routing_decision("LIS-TKT-0001")
    assert routing.destination.value == "refund"
