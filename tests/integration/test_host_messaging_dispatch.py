"""Integration test: the orchestrator's host-messaging pre-step.

Dispatches host-messaging only for a reservation with no qualifying
host_cancelled_at, and never for one already handed off to safety. See
spec.md Acceptance Scenarios and Edge Cases for User Story 5.
"""

from typing import Any

from stranded_guest_helper.agents.orchestrator import dispatch_triage_for_all
from stranded_guest_helper.server import state


async def _noop(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    pass


async def test_dispatches_host_messaging_only_for_reservations_with_no_qualifying_cancellation():
    # LIS-TKT-0001 has a host_cancelled_at the same day as check_in (fixture
    # data) -- qualifies on its own. Clear it on LIS-TKT-0002 to simulate
    # one of the 4 real tickets needing host contact (rules doc §3).
    state.reservations["LIS-TKT-0002"].host_cancelled_at = None

    host_messaging_calls: list[str] = []

    async def recording_host_messaging(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        host_messaging_calls.append(reservation_id)

    await dispatch_triage_for_all(
        run_triage_fn=_noop,
        run_rebooking_fn=_noop,
        run_refund_fn=_noop,
        run_host_messaging_fn=recording_host_messaging,
    )

    assert "LIS-TKT-0002" in host_messaging_calls
    assert "LIS-TKT-0001" not in host_messaging_calls


async def test_never_dispatches_host_messaging_for_an_already_handed_off_reservation():
    state.reservations["LIS-TKT-0002"].host_cancelled_at = None
    state.reservations["LIS-TKT-0002"].safety_handoff = True

    host_messaging_calls: list[str] = []

    async def recording_host_messaging(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        host_messaging_calls.append(reservation_id)

    await dispatch_triage_for_all(
        run_triage_fn=_noop,
        run_rebooking_fn=_noop,
        run_refund_fn=_noop,
        run_host_messaging_fn=recording_host_messaging,
    )

    assert host_messaging_calls == []
