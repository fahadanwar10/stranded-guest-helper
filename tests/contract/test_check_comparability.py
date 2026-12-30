"""Contract test for check_comparability. See contracts/check_comparability.md."""

from stranded_guest_helper.agents.derived_tools.check_comparability import check_comparability


async def test_reports_comparable_true_for_a_passing_listing(call_tool):
    result = await call_tool(check_comparability, reservation_id="LIS-TKT-0001", listing_id="LST-100001")
    assert result == {
        "status": "ok",
        "reservation_id": "LIS-TKT-0001",
        "listing_id": "LST-100001",
        "comparable": True,
    }


async def test_reports_comparable_false_for_a_failing_listing(call_tool):
    # LST-100002 is priced one cent above the ceiling for LIS-TKT-0001.
    result = await call_tool(check_comparability, reservation_id="LIS-TKT-0001", listing_id="LST-100002")
    assert result["comparable"] is False


async def test_rejects_unknown_reservation(call_tool):
    result = await call_tool(check_comparability, reservation_id="LIS-TKT-9999", listing_id="LST-100001")
    assert result["status"] == "rejected"
    assert result["reason"] == "reservation_not_found"


async def test_rejects_unknown_listing(call_tool):
    result = await call_tool(check_comparability, reservation_id="LIS-TKT-0001", listing_id="LST-999999")
    assert result["status"] == "rejected"
    assert result["reason"] == "listing_not_found"
