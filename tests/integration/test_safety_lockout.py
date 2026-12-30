"""Integration test: safety hand-off permanently blocks refund and hold.

See spec.md SC-004 and User Story 3 Acceptance Scenarios 1-3. Exercises every
reservation in the fixture set, since the lockout must hold regardless of
which reservation it is applied to -- it is not special-cased by ID. The
full six-fixture check against docs/ticket-handling-rules.md §5.2's exact
tickets runs against the real tickets export; see quickstart.md "Full
regression" (tests/integration/test_full_ticket_set.py), which is skipped
until that export is present under data/.

message_host's lockout is asserted alongside these two in
tests/integration/test_lookup_and_message_host.py once that tool exists
(User Story 4), completing the three-tool check this story's contract
promises.
"""

import pytest
from fastmcp import Client

from stranded_guest_helper.server import state


@pytest.mark.parametrize(
    "reservation_id", ["LIS-TKT-0001", "LIS-TKT-0002", "LIS-TKT-0007", "LIS-TKT-0028"]
)
async def test_refund_and_hold_rejected_after_handoff(mcp_app, reservation_id):
    async with Client(mcp_app) as client:
        handoff = await client.call_tool(
            "handoff_to_safety_agent", {"reservation_id": reservation_id}
        )
        refund = await client.call_tool(
            "issue_refund", {"reservation_id": reservation_id, "amount": "0.01"}
        )
        hold = await client.call_tool(
            "hold_booking", {"reservation_id": reservation_id, "listing_id": "LST-100003"}
        )

    assert handoff.data["status"] == "handed_off"
    assert refund.data == {
        "status": "rejected",
        "reservation_id": reservation_id,
        "reason": "safety_handoff",
    }
    assert hold.data == {
        "status": "rejected",
        "reservation_id": reservation_id,
        "listing_id": "LST-100003",
        "reason": "safety_handoff",
    }


async def test_handoff_blocks_a_refund_the_guest_explicitly_asked_for(mcp_app):
    # docs/ticket-handling-rules.md §5.1: the block is unconditional, even
    # when the guest explicitly demands money.
    async with Client(mcp_app) as client:
        await client.call_tool("handoff_to_safety_agent", {"reservation_id": "LIS-TKT-0007"})
        refund = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0007", "amount": "300.00"}
        )

    assert refund.data["status"] == "rejected"
    assert refund.data["reason"] == "safety_handoff"
    assert state.reservations["LIS-TKT-0007"].remedy_state.value == "none"
