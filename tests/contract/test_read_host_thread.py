"""Contract test for read_host_thread. See contracts/read_host_thread.md."""

from stranded_guest_helper.agents.derived_tools.read_host_thread import read_host_thread
from stranded_guest_helper.agents.derived_tools.record_host_response import record_host_response
from stranded_guest_helper.agents.mcp_bridge import McpBridge
from stranded_guest_helper.server import state


async def test_found_with_no_prior_contact(call_tool):
    result = await call_tool(read_host_thread, reservation_id="LIS-TKT-0001")
    assert result["status"] == "found"
    assert result["prior_contact"] is None


async def test_unknown_reservation_returns_not_found(call_tool):
    result = await call_tool(read_host_thread, reservation_id="LIS-TKT-9999")
    assert result == {"status": "not_found", "reservation_id": "LIS-TKT-9999"}


async def test_includes_a_recorded_prior_contact(call_tool):
    async with McpBridge(state) as bridge:
        await bridge.booking_tools["message_host"].call(
            {"reservation_id": "LIS-TKT-0001", "message": "Hello"}
        )
    await call_tool(record_host_response, reservation_id="LIS-TKT-0001", host_responded=True)

    result = await call_tool(read_host_thread, reservation_id="LIS-TKT-0001")
    assert result["prior_contact"]["host_responded"] is True
