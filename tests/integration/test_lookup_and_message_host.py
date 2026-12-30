"""Integration test for User Story 4, and the message_host leg of the
User Story 3 safety-lockout guarantee (see test_safety_lockout.py's
docstring: this completes the three-tool check across every fixture
reservation).
"""

import pytest
from fastmcp import Client


async def test_lookup_unknown_then_message_known_reservation(mcp_app):
    async with Client(mcp_app) as client:
        lookup = await client.call_tool(
            "lookup_reservation", {"reservation_id": "LIS-TKT-9999"}
        )
        message = await client.call_tool(
            "message_host",
            {"reservation_id": "LIS-TKT-0001", "message": "Checking if you're reachable."},
        )

    assert lookup.data["status"] == "not_found"
    assert message.data["status"] == "sent"


@pytest.mark.parametrize(
    "reservation_id", ["LIS-TKT-0001", "LIS-TKT-0002", "LIS-TKT-0007", "LIS-TKT-0028"]
)
async def test_message_host_rejected_after_handoff(mcp_app, reservation_id):
    async with Client(mcp_app) as client:
        await client.call_tool("handoff_to_safety_agent", {"reservation_id": reservation_id})
        message = await client.call_tool(
            "message_host", {"reservation_id": reservation_id, "message": "Hello"}
        )

    assert message.data == {
        "status": "rejected",
        "reservation_id": reservation_id,
        "reason": "safety_handoff",
    }
