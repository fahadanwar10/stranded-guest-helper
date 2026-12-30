"""Contract test for lookup_reservation. See contracts/lookup_reservation.md."""

from fastmcp import Client


async def test_returns_found_with_full_stay_facts(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "lookup_reservation", {"reservation_id": "LIS-TKT-0001"}
        )
    assert result.data == {
        "status": "found",
        "reservation_id": "LIS-TKT-0001",
        "check_in_date": "2026-11-16",
        "check_out_date": "2026-11-20",
        "party_size": 2,
        "bedrooms": 1,
        "nightly_price": "110.00",
        "total_paid": "440.00",
        "remedy_state": "none",
        "safety_handoff": False,
    }


async def test_unknown_reservation_returns_not_found(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "lookup_reservation", {"reservation_id": "LIS-TKT-9999"}
        )
    assert result.data == {"status": "not_found", "reservation_id": "LIS-TKT-9999"}


async def test_reflects_current_remedy_and_safety_state(mcp_app):
    async with Client(mcp_app) as client:
        await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100001"}
        )
        result = await client.call_tool(
            "lookup_reservation", {"reservation_id": "LIS-TKT-0001"}
        )
    assert result.data["remedy_state"] == "held"
