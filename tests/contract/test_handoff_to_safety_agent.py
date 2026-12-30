"""Contract test for handoff_to_safety_agent. See contracts/handoff_to_safety_agent.md."""

from fastmcp import Client

from stranded_guest_helper.server import state


async def test_hands_off_a_known_reservation(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "handoff_to_safety_agent", {"reservation_id": "LIS-TKT-0007"}
        )
    assert result.data == {"status": "handed_off", "reservation_id": "LIS-TKT-0007"}
    assert state.reservations["LIS-TKT-0007"].safety_handoff is True


async def test_unknown_reservation_returns_not_found(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "handoff_to_safety_agent", {"reservation_id": "LIS-TKT-9999"}
        )
    assert result.data == {"status": "not_found", "reservation_id": "LIS-TKT-9999"}


async def test_idempotent_on_repeated_calls(mcp_app):
    async with Client(mcp_app) as client:
        first = await client.call_tool(
            "handoff_to_safety_agent", {"reservation_id": "LIS-TKT-0007"}
        )
        second = await client.call_tool(
            "handoff_to_safety_agent", {"reservation_id": "LIS-TKT-0007"}
        )
    assert first.data["status"] == "handed_off"
    assert second.data["status"] == "handed_off"


async def test_succeeds_even_if_reservation_already_has_a_remedy(mcp_app):
    async with Client(mcp_app) as client:
        refund = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0001", "amount": "100.00"}
        )
        handoff = await client.call_tool(
            "handoff_to_safety_agent", {"reservation_id": "LIS-TKT-0001"}
        )
    assert refund.data["status"] == "refunded"
    assert handoff.data["status"] == "handed_off"
