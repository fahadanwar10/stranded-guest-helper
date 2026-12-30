"""Contract test for classify_ticket's own validation. See contracts/classify_ticket.md.

No live model call -- this tests the tool's validation of a given
classification, not classification itself.
"""

from stranded_guest_helper.agents.derived_tools.classify_ticket import classify_ticket
from stranded_guest_helper.server import state


async def test_records_a_valid_non_safety_classification(call_tool):
    result = await call_tool(classify_ticket, 
        reservation_id="LIS-TKT-0001",
        ticket_type="rebooking",
        safety_signals=[],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )
    assert result == {"status": "recorded", "reservation_id": "LIS-TKT-0001", "ticket_type": "rebooking"}
    stored = state.get_classification("LIS-TKT-0001")
    assert stored.ticket_type.value == "rebooking"
    assert stored.qualifies is True


async def test_records_a_valid_safety_classification(call_tool):
    result = await call_tool(classify_ticket, 
        reservation_id="LIS-TKT-0007",
        ticket_type="safety",
        safety_signals=["injury_or_medical_need"],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )
    assert result["status"] == "recorded"


async def test_rejects_safety_type_with_no_signals(call_tool):
    result = await call_tool(classify_ticket, 
        reservation_id="LIS-TKT-0007",
        ticket_type="safety",
        safety_signals=[],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )
    assert result["status"] == "rejected"
    assert result["reason"] == "safety_signals_required_for_safety_type"


async def test_rejects_non_safety_type_with_signals(call_tool):
    result = await call_tool(classify_ticket, 
        reservation_id="LIS-TKT-0001",
        ticket_type="rebooking",
        safety_signals=["injury_or_medical_need"],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )
    assert result["status"] == "rejected"
    assert result["reason"] == "safety_signals_must_be_empty"


async def test_rejects_qualifies_true_with_no_condition(call_tool):
    result = await call_tool(classify_ticket, 
        reservation_id="LIS-TKT-0001",
        ticket_type="refund",
        safety_signals=[],
        qualifies=True,
        qualifying_condition=None,
    )
    assert result["status"] == "rejected"
    assert result["reason"] == "qualifying_condition_required"


async def test_rejects_unknown_reservation(call_tool):
    result = await call_tool(classify_ticket, 
        reservation_id="LIS-TKT-9999",
        ticket_type="refund",
        safety_signals=[],
        qualifies=False,
        qualifying_condition=None,
    )
    assert result["status"] == "rejected"
    assert result["reason"] == "reservation_not_found"
