"""Integration test: refund cap uses total_paid as-is, and one remedy per stay.

Fixture LIS-TKT-0028 mirrors docs/ticket-handling-rules.md §7.1: 4 nights at
EUR 120.00/night computes to EUR 480.00, but total_paid is EUR 432.00 because
of a promo code. See spec.md SC-003 and User Story 2 Acceptance Scenarios 1-3.
"""

from fastmcp import Client


async def test_refund_uses_total_paid_not_nights_times_price(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0028", "amount": "432.00"}
        )
    assert result.data == {
        "status": "refunded",
        "reservation_id": "LIS-TKT-0028",
        "amount": "432.00",
    }


async def test_refund_above_total_paid_is_rejected_even_if_nights_times_price_is_higher(mcp_app):
    # Nights x nightly_price for LIS-TKT-0028 is EUR 480.00; the cap must stay
    # at total_paid (EUR 432.00), never climb to match that higher figure.
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0028", "amount": "480.00"}
        )
    assert result.data["status"] == "rejected"
    assert result.data["reason"] == "amount_exceeds_total_paid"


async def test_hold_rejected_after_refund_one_remedy_per_stay(mcp_app):
    async with Client(mcp_app) as client:
        refund = await client.call_tool(
            "issue_refund", {"reservation_id": "LIS-TKT-0028", "amount": "432.00"}
        )
        hold = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0028", "listing_id": "LST-100003"}
        )
    assert refund.data["status"] == "refunded"
    assert hold.data["status"] == "rejected"
    assert hold.data["reason"] == "already_has_remedy"
