"""Integration test for spec.md User Story 2's four acceptance scenarios:
a forbidden tool is structurally absent from each agent's built tool list.
"""

from stranded_guest_helper.agents import allowlists
from stranded_guest_helper.models import AgentRole


def _names(role, booking_tools):
    return {t.name for t in allowlists.build_tools_for(role, booking_tools)}


def test_triage_and_host_messaging_never_see_money_or_booking_tools(stub_catalog):
    for role in (AgentRole.TRIAGE, AgentRole.HOST_MESSAGING):
        names = _names(role, stub_catalog)
        assert "issue_refund" not in names
        assert "hold_booking" not in names


def test_rebooking_never_sees_issue_refund(stub_catalog):
    assert "issue_refund" not in _names(AgentRole.REBOOKING, stub_catalog)


def test_refund_never_sees_hold_booking(stub_catalog):
    assert "hold_booking" not in _names(AgentRole.REFUND, stub_catalog)


def test_host_messaging_never_sees_handoff_to_safety_agent(stub_catalog):
    assert "handoff_to_safety_agent" not in _names(AgentRole.HOST_MESSAGING, stub_catalog)
