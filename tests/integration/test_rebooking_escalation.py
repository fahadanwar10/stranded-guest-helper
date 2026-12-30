"""Integration test: no comparable listing -> escalate, never leave open.

See spec.md FR-007 and User Story 3 Acceptance Scenario 2. Exhausts every
fixture listing LIS-TKT-0002 could otherwise match, then confirms
search_open_listings genuinely returns none and escalate_to_refund is the
correct next step -- the same sequence the rebooking agent follows.
"""

from stranded_guest_helper.agents.derived_tools.escalate_to_refund import escalate_to_refund
from stranded_guest_helper.agents.mcp_bridge import McpBridge
from stranded_guest_helper.server import state


async def test_escalates_when_search_finds_no_comparable_listing(call_tool):
    async with McpBridge(state) as bridge:
        hold = bridge.booking_tools["hold_booking"]
        search = bridge.booking_tools["search_open_listings"]

        # Only LST-100003 is within LIS-TKT-0002's price ceiling and
        # currently available (LST-100001/100002 are too expensive;
        # LST-100004/100005 are already on_hold/booked). Hold it against a
        # different reservation first so nothing remains comparable.
        hold_result = await hold.call(
            {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100003"}
        )
        assert '"status":"held"' in hold_result[0]["text"]

        search_result = await search.call({"reservation_id": "LIS-TKT-0002"})
        assert search_result[0]["text"] == (
            '{"status":"ok","reservation_id":"LIS-TKT-0002","listings":[]}'
        )

    escalation = await call_tool(
        escalate_to_refund, reservation_id="LIS-TKT-0002", reason="no_comparable_listing"
    )

    assert escalation["status"] == "escalated"
    routing = state.get_routing_decision("LIS-TKT-0002")
    assert routing.destination.value == "refund"
