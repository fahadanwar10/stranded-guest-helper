"""Integration test: the uplift ledger and the EUR 9,000 budget overrun.

See spec.md FR-009, SC-005, and data-model.md UpliftLedgerEntry.
"""

from decimal import Decimal

from stranded_guest_helper.agents.mcp_bridge import McpBridge
from stranded_guest_helper.server import state


async def test_successful_hold_appends_an_uplift_ledger_entry():
    async with McpBridge(state) as bridge:
        hold = bridge.booking_tools["hold_booking"]
        # LST-100001 (132.00/night) vs LIS-TKT-0001 (110.00/night, 4 nights):
        # uplift = (132.00 - 110.00) * 4 = 88.00
        result = await hold.call({"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100001"})

    assert '"status":"held"' in result[0]["text"]
    assert len(state.uplift_ledger) == 1
    entry = state.uplift_ledger[0]
    assert entry.reservation_id == "LIS-TKT-0001"
    assert entry.uplift_amount == Decimal("88.00")
    assert state.cumulative_uplift == Decimal("88.00")
    assert state.uplift_overrun == Decimal("0.00")


async def test_rejected_hold_does_not_append_a_ledger_entry():
    async with McpBridge(state) as bridge:
        hold = bridge.booking_tools["hold_booking"]
        await hold.call({"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100004"})  # on_hold

    assert state.uplift_ledger == []


async def test_a_qualifying_hold_still_succeeds_once_the_budget_is_exceeded():
    # Manually push cumulative uplift past the EUR 9,000 budget, then confirm
    # a further qualifying hold still succeeds (spec FR-009: no stopping,
    # no queueing -- only the per-booking 120% ceiling is binding).
    from datetime import UTC, datetime

    from stranded_guest_helper.models import UpliftLedgerEntry

    state.uplift_ledger.append(
        UpliftLedgerEntry(
            reservation_id="LIS-TKT-SEED",
            uplift_amount=Decimal("9000.00"),
            recorded_at=datetime.now(UTC),
        )
    )
    assert state.uplift_overrun == Decimal("0.00")  # exactly at budget, no overrun yet

    async with McpBridge(state) as bridge:
        hold = bridge.booking_tools["hold_booking"]
        result = await hold.call({"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100001"})

    assert '"status":"held"' in result[0]["text"]
    assert state.cumulative_uplift == Decimal("9088.00")
    assert state.uplift_overrun == Decimal("88.00")
