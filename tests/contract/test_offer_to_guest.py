"""Contract test for offer_to_guest. See contracts/offer_to_guest.md."""

from stranded_guest_helper.agents.derived_tools.offer_to_guest import offer_to_guest
from stranded_guest_helper.server import state


async def test_records_an_offer(call_tool):
    result = await call_tool(offer_to_guest, reservation_id="LIS-TKT-0001", listing_id="LST-100001")
    assert result == {"status": "offered", "reservation_id": "LIS-TKT-0001", "listing_id": "LST-100001"}
    assert ("LIS-TKT-0001", "LST-100001") in state.offers


async def test_rejects_unknown_reservation(call_tool):
    result = await call_tool(offer_to_guest, reservation_id="LIS-TKT-9999", listing_id="LST-100001")
    assert result["status"] == "rejected"
    assert result["reason"] == "reservation_not_found"
