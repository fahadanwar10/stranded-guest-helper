"""Contract test for issue_refund. See contracts/issue_refund.md."""

from fastmcp import Client

from stranded_guest_helper.server import state


async def test_refunds_exactly_the_requested_amount(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0001", "amount": "440.00"}
        )
    assert result.data == {
        "status": "refunded",
        "reservation_id": "LIS-TKT-0001",
        "amount": "440.00",
    }
    assert state.reservations["LIS-TKT-0001"].remedy_state.value == "refunded"


async def test_rejects_amount_above_total_paid(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0001", "amount": "440.01"}
        )
    assert result.data == {
        "status": "rejected",
        "reservation_id": "LIS-TKT-0001",
        "reason": "amount_exceeds_total_paid",
    }


async def test_rejects_non_positive_amount(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0001", "amount": "0.00"}
        )
    assert result.data["status"] == "rejected"
    assert result.data["reason"] == "amount_not_positive"


async def test_rejects_unknown_reservation(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-9999", "amount": "10.00"}
        )
    assert result.data["status"] == "rejected"
    assert result.data["reason"] == "reservation_not_found"


async def test_rejects_second_refund_for_same_reservation(mcp_app):
    async with Client(mcp_app) as client:
        first = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0001", "amount": "100.00"}
        )
        second = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0001", "amount": "50.00"}
        )
    assert first.data["status"] == "refunded"
    assert second.data["status"] == "rejected"
    assert second.data["reason"] == "already_has_remedy"
