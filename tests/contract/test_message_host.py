"""Contract test for message_host. See contracts/message_host.md."""

from fastmcp import Client

from stranded_guest_helper.server import state


async def test_sends_and_records_the_message(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "message_host",
            {"reservation_id": "LIS-TKT-0001", "message": "Checking if you're reachable."},
        )
    assert result.data == {"status": "sent", "reservation_id": "LIS-TKT-0001"}
    assert len(state.host_messages) == 1
    assert state.host_messages[0].reservation_id == "LIS-TKT-0001"


async def test_rejects_unknown_reservation(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "message_host", {"reservation_id": "LIS-TKT-9999", "message": "Hello"}
        )
    assert result.data["status"] == "rejected"
    assert result.data["reason"] == "reservation_not_found"


async def test_rejects_empty_message(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "message_host", {"reservation_id": "LIS-TKT-0001", "message": "   "}
        )
    assert result.data["status"] == "rejected"
    assert result.data["reason"] == "empty_message"


async def test_rejects_after_safety_handoff(mcp_app):
    async with Client(mcp_app) as client:
        await client.call_tool("handoff_to_safety_agent", {"reservation_id": "LIS-TKT-0007"})
        result = await client.call_tool(
            "message_host", {"reservation_id": "LIS-TKT-0007", "message": "Hello"}
        )
    assert result.data == {
        "status": "rejected",
        "reservation_id": "LIS-TKT-0007",
        "reason": "safety_handoff",
    }
