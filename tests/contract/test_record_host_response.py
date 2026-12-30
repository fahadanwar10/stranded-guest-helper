"""Contract test for record_host_response. See contracts/record_host_response.md."""

from stranded_guest_helper.agents.derived_tools.record_host_response import record_host_response
from stranded_guest_helper.agents.mcp_bridge import McpBridge
from stranded_guest_helper.server import state


async def test_rejects_when_no_prior_contact_attempt(call_tool):
    result = await call_tool(record_host_response, reservation_id="LIS-TKT-0001", host_responded=False)
    assert result["status"] == "rejected"
    assert result["reason"] == "no_contact_attempt"


async def test_records_after_a_prior_contact_attempt(call_tool):
    async with McpBridge(state) as bridge:
        await bridge.booking_tools["message_host"].call(
            {"reservation_id": "LIS-TKT-0001", "message": "Hello"}
        )
    result = await call_tool(record_host_response, reservation_id="LIS-TKT-0001", host_responded=False)
    assert result == {"status": "recorded", "reservation_id": "LIS-TKT-0001", "host_responded": False}
    assert len(state.host_contact_records) == 1


async def test_rejects_unknown_reservation(call_tool):
    result = await call_tool(record_host_response, reservation_id="LIS-TKT-9999", host_responded=False)
    assert result["status"] == "rejected"
    assert result["reason"] == "reservation_not_found"
