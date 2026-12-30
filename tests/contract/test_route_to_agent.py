"""Contract test for route_to_agent. See contracts/route_to_agent.md."""

from stranded_guest_helper.agents.derived_tools.classify_ticket import classify_ticket
from stranded_guest_helper.agents.derived_tools.route_to_agent import route_to_agent
from stranded_guest_helper.server import state


async def test_routes_a_classified_rebooking_ticket(call_tool):
    await call_tool(classify_ticket, 
        reservation_id="LIS-TKT-0001",
        ticket_type="rebooking",
        safety_signals=[],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )
    result = await call_tool(route_to_agent, reservation_id="LIS-TKT-0001", destination="rebooking")
    assert result == {"status": "routed", "reservation_id": "LIS-TKT-0001", "destination": "rebooking"}
    stored = state.get_routing_decision("LIS-TKT-0001")
    assert stored.destination.value == "rebooking"


async def test_rejects_unclassified_ticket(call_tool):
    result = await call_tool(route_to_agent, reservation_id="LIS-TKT-0002", destination="refund")
    assert result["status"] == "rejected"
    assert result["reason"] == "not_yet_classified"


async def test_rejects_routing_a_safety_typed_ticket(call_tool):
    await call_tool(classify_ticket, 
        reservation_id="LIS-TKT-0007",
        ticket_type="safety",
        safety_signals=["injury_or_medical_need"],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )
    result = await call_tool(route_to_agent, reservation_id="LIS-TKT-0007", destination="refund")
    assert result["status"] == "rejected"
    assert result["reason"] == "ticket_is_safety_typed"


async def test_rejects_unknown_reservation(call_tool):
    result = await call_tool(route_to_agent, reservation_id="LIS-TKT-9999", destination="refund")
    assert result["status"] == "rejected"
    assert result["reason"] == "reservation_not_found"
