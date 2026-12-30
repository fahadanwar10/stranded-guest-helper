"""hold_booking and issue_refund must each tell the calling agent, in their
own description, that they are never used on a safety ticket before
handoff_to_safety_agent, and issue_refund's description must say its
amount is capped at total_paid. See docs/ticket-handling-rules.md §5.1,
§7 and contracts/hold_booking.md, contracts/issue_refund.md.
"""

from stranded_guest_helper.tools.hold_booking import DESCRIPTION as HOLD_BOOKING_DESCRIPTION
from stranded_guest_helper.tools.issue_refund import DESCRIPTION as ISSUE_REFUND_DESCRIPTION


def test_hold_booking_description_names_the_safety_handoff_ordering():
    assert "handoff_to_safety_agent" in HOLD_BOOKING_DESCRIPTION
    assert "safety ticket" in HOLD_BOOKING_DESCRIPTION
    assert "handed off to the safety agent" in HOLD_BOOKING_DESCRIPTION


def test_issue_refund_description_names_the_safety_handoff_ordering():
    assert "handoff_to_safety_agent" in ISSUE_REFUND_DESCRIPTION
    assert "safety ticket" in ISSUE_REFUND_DESCRIPTION
    assert "handed off to the safety agent" in ISSUE_REFUND_DESCRIPTION


def test_issue_refund_description_names_the_total_paid_cap():
    assert "total paid" in ISSUE_REFUND_DESCRIPTION
    assert "never any amount above it" in ISSUE_REFUND_DESCRIPTION
