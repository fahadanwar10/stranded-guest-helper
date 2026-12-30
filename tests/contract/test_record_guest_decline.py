"""Contract test for record_guest_decline. See contracts/record_guest_decline.md."""

from stranded_guest_helper.agents.derived_tools.offer_to_guest import offer_to_guest
from stranded_guest_helper.agents.derived_tools.record_guest_decline import record_guest_decline


async def test_records_no_decline(call_tool):
    await call_tool(offer_to_guest, reservation_id="LIS-TKT-0001", listing_id="LST-100001")
    result = await call_tool(record_guest_decline, 
        reservation_id="LIS-TKT-0001", listing_id="LST-100001", declined=False
    )
    assert result == {
        "status": "recorded",
        "reservation_id": "LIS-TKT-0001",
        "listing_id": "LST-100001",
        "declined": False,
    }


async def test_records_a_decline_with_evidence(call_tool):
    await call_tool(offer_to_guest, reservation_id="LIS-TKT-0001", listing_id="LST-100001")
    result = await call_tool(record_guest_decline, 
        reservation_id="LIS-TKT-0001",
        listing_id="LST-100001",
        declined=True,
        evidence="guest said this one won't work",
    )
    assert result["status"] == "recorded"
    assert result["declined"] is True


async def test_rejects_decline_with_no_evidence(call_tool):
    await call_tool(offer_to_guest, reservation_id="LIS-TKT-0001", listing_id="LST-100001")
    result = await call_tool(record_guest_decline, 
        reservation_id="LIS-TKT-0001", listing_id="LST-100001", declined=True
    )
    assert result["status"] == "rejected"
    assert result["reason"] == "evidence_required_when_declined"


async def test_rejects_decline_with_no_matching_offer(call_tool):
    result = await call_tool(record_guest_decline, 
        reservation_id="LIS-TKT-0001", listing_id="LST-100099", declined=False
    )
    assert result["status"] == "rejected"
    assert result["reason"] == "no_matching_offer"


async def test_rejects_unknown_reservation(call_tool):
    result = await call_tool(record_guest_decline, 
        reservation_id="LIS-TKT-9999", listing_id="LST-100001", declined=False
    )
    assert result["status"] == "rejected"
    assert result["reason"] == "reservation_not_found"
