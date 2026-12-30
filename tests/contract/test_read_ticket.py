"""Contract test for read_ticket. See contracts/read_ticket.md."""

from stranded_guest_helper.agents.derived_tools.read_ticket import read_ticket


async def test_returns_found_with_full_ticket_record(call_tool):
    result = await call_tool(read_ticket, reservation_id="LIS-TKT-0001")
    assert result["status"] == "found"
    assert result["reservation_id"] == "LIS-TKT-0001"
    assert "guest_message" in result
    assert "guest_requested" in result
    assert "guest_language" in result
    assert "host_cancelled_at" in result
    assert "host_last_reply_at" in result
    assert "remedy_state" in result
    assert "safety_handoff" in result


async def test_unknown_reservation_returns_not_found(call_tool):
    result = await call_tool(read_ticket, reservation_id="LIS-TKT-9999")
    assert result == {"status": "not_found", "reservation_id": "LIS-TKT-9999"}


async def test_null_host_timestamps_are_not_an_error(call_tool):
    # LIS-TKT-0001's fixture row has no host_last_reply_at.
    result = await call_tool(read_ticket, reservation_id="LIS-TKT-0001")
    assert result["host_last_reply_at"] is None
