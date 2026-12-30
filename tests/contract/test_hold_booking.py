"""Contract test for hold_booking. See contracts/hold_booking.md."""

from fastmcp import Client

from stranded_guest_helper.server import state


async def test_holds_a_comparable_available_listing(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100001"}
        )
    assert result.data == {
        "status": "held",
        "reservation_id": "LIS-TKT-0001",
        "listing_id": "LST-100001",
        "nightly_price": "132.00",
    }
    assert state.listings["LST-100001"].status.value == "on_hold"
    assert state.reservations["LIS-TKT-0001"].remedy_state.value == "held"
    assert state.reservations["LIS-TKT-0001"].held_listing_id == "LST-100001"


async def test_rejects_unavailable_listing(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100004"}
        )
    assert result.data == {
        "status": "rejected",
        "reservation_id": "LIS-TKT-0001",
        "listing_id": "LST-100004",
        "reason": "listing_unavailable",
    }


async def test_rejects_unknown_reservation(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-9999", "listing_id": "LST-100001"}
        )
    assert result.data["status"] == "rejected"
    assert result.data["reason"] == "reservation_not_found"


async def test_rejects_unknown_listing(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-999999"}
        )
    assert result.data["status"] == "rejected"
    assert result.data["reason"] == "listing_not_found"


async def test_rejects_non_comparable_listing(mcp_app):
    # LST-100002 is priced one cent above the ceiling for LIS-TKT-0001.
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100002"}
        )
    assert result.data["status"] == "rejected"
    assert result.data["reason"] == "not_comparable"
