"""Contract test for escalate_to_refund. See contracts/escalate_to_refund.md."""

from stranded_guest_helper.agents.derived_tools.escalate_to_refund import escalate_to_refund
from stranded_guest_helper.server import state


async def test_records_a_routing_decision_to_refund(call_tool):
    result = await call_tool(escalate_to_refund, 
        reservation_id="LIS-TKT-0001", reason="no_comparable_listing"
    )
    assert result == {
        "status": "escalated",
        "reservation_id": "LIS-TKT-0001",
        "reason": "no_comparable_listing",
    }
    routing = state.get_routing_decision("LIS-TKT-0001")
    assert routing.destination.value == "refund"


async def test_rejects_unknown_reservation(call_tool):
    result = await call_tool(escalate_to_refund, reservation_id="LIS-TKT-9999", reason="guest_declined")
    assert result["status"] == "rejected"
    assert result["reason"] == "reservation_not_found"
