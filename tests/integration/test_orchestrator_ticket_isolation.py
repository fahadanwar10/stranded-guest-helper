"""Integration test: one ticket's failure doesn't abort the rest of the
batch. See spec.md (002) FR-013/the orchestrator's own docstring, and the
real-run failure this fixes (a malformed classify_ticket call previously
killed every ticket after it, not just the one that failed).
"""

from typing import Any

from stranded_guest_helper.agents.derived_tools.classify_ticket import classify_ticket
from stranded_guest_helper.agents.derived_tools.route_to_agent import route_to_agent
from stranded_guest_helper.agents.orchestrator import dispatch_triage_for_all


async def _noop(reservation_id: str, booking_tools: dict[str, Any]) -> None:
    pass


async def test_a_failing_ticket_does_not_stop_the_rest_of_the_batch():
    processed: list[str] = []

    async def flaky_triage(reservation_id: str, booking_tools: dict[str, Any]) -> None:
        if reservation_id == "LIS-TKT-0007":
            raise RuntimeError("simulated malformed tool call")
        processed.append(reservation_id)
        await classify_ticket.func(
            reservation_id=reservation_id,
            ticket_type="rebooking",
            safety_signals=[],
            qualifies=True,
            qualifying_condition="host_cancelled_within_30_days",
        )
        await route_to_agent.func(reservation_id=reservation_id, destination="rebooking")

    await dispatch_triage_for_all(
        run_triage_fn=flaky_triage,
        run_rebooking_fn=_noop,
        run_refund_fn=_noop,
        run_host_messaging_fn=_noop,
    )

    # LIS-TKT-0007 failed, but every other fixture ticket was still attempted.
    assert "LIS-TKT-0007" not in processed
    assert "LIS-TKT-0001" in processed
    assert "LIS-TKT-0002" in processed
    assert "LIS-TKT-0028" in processed
