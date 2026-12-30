"""Integration test: a held listing becomes unavailable to a second reservation.

See spec.md SC-002 and User Story 1 Acceptance Scenario 2.
"""

from fastmcp import Client


async def test_second_hold_on_same_listing_is_rejected(mcp_app):
    async with Client(mcp_app) as client:
        first = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100001"}
        )
        second = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0007", "listing_id": "LST-100001"}
        )

    assert first.data["status"] == "held"
    assert second.data["status"] == "rejected"
    assert second.data["reason"] == "listing_unavailable"
