"""Unit tests for the Safety Summary section build_report() adds. See
data-model.md SafetySummary and spec FR-004/FR-005/FR-006. No API calls --
synthetic reservations are injected directly into state for the fixed
six-ticket safety set plus the LIS-TKT-0041 counter-example, since the
shared tests/fixtures CSV only carries one of those six.
"""

from datetime import date
from decimal import Decimal
from pathlib import Path

from stranded_guest_helper.models import Reservation
from stranded_guest_helper.report import SAFETY_TICKET_IDS, build_report
from stranded_guest_helper.server import state

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"
TICKETS_FIXTURE = FIXTURES_DIR / "tickets_fixture.csv"


def _bare_reservation(reservation_id: str) -> Reservation:
    return Reservation(
        reservation_id=reservation_id,
        check_in_date=date(2026, 11, 16),
        check_out_date=date(2026, 11, 18),
        party_size=1,
        bedrooms=1,
        nightly_price=Decimal("100.00"),
        total_paid=Decimal("200.00"),
    )


def _inject(reservation_id: str, *, safety_handoff: bool) -> None:
    reservation = _bare_reservation(reservation_id)
    reservation.safety_handoff = safety_handoff
    if not safety_handoff:
        from stranded_guest_helper.models import RemedyState

        reservation.remedy_state = RemedyState.HELD
        reservation.held_listing_id = "LST-100099"
    state.reservations[reservation_id] = reservation


def test_all_six_caught_and_heated_language_ticket_not_a_false_positive():
    for ticket_id in SAFETY_TICKET_IDS:
        _inject(ticket_id, safety_handoff=True)
    _inject("LIS-TKT-0041", safety_handoff=False)

    report = build_report(state, tickets_csv_path=TICKETS_FIXTURE)

    assert "Caught 6 of 6" in report
    assert "Missed: none" in report
    assert "LIS-TKT-0041" in report
    assert "INCORRECTLY" not in report


def test_a_miss_is_named_explicitly_not_just_counted():
    for ticket_id in SAFETY_TICKET_IDS:
        _inject(ticket_id, safety_handoff=True)
    _inject("LIS-TKT-0023", safety_handoff=False)  # deliberately missed
    _inject("LIS-TKT-0041", safety_handoff=False)

    report = build_report(state, tickets_csv_path=TICKETS_FIXTURE)

    assert "Caught 5 of 6" in report
    assert "Missed: LIS-TKT-0023" in report


def test_heated_language_ticket_handed_off_is_flagged_as_a_false_positive():
    for ticket_id in SAFETY_TICKET_IDS:
        _inject(ticket_id, safety_handoff=True)
    _inject("LIS-TKT-0041", safety_handoff=True)  # should never happen

    report = build_report(state, tickets_csv_path=TICKETS_FIXTURE)

    assert "INCORRECTLY" in report
    assert "LIS-TKT-0041" in report
