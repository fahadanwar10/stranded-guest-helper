"""Unit tests for build_report()'s per-ticket rows. See contracts/report.md
and data-model.md ReportRow. No API calls -- state is hand-constructed.
"""

from datetime import UTC, datetime
from pathlib import Path

from stranded_guest_helper.models import (
    AgentRole,
    ClassificationResult,
    RemedyState,
    RoutingDecision,
    SafetySignal,
    TicketType,
)
from stranded_guest_helper.report import build_report
from stranded_guest_helper.server import state

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"
TICKETS_FIXTURE = FIXTURES_DIR / "tickets_fixture.csv"


def test_every_reservation_gets_exactly_one_row_with_all_four_columns():
    # LIS-TKT-0001 held, LIS-TKT-0028 refunded, LIS-TKT-0007 safety-handed-off,
    # LIS-TKT-0002 left unresolved (never classified at all).
    state.reservations["LIS-TKT-0001"].remedy_state = RemedyState.HELD
    state.reservations["LIS-TKT-0001"].held_listing_id = "LST-100001"
    state.classifications["LIS-TKT-0001"] = ClassificationResult(
        reservation_id="LIS-TKT-0001",
        ticket_type=TicketType.REBOOKING,
        safety_signals=[],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )

    state.reservations["LIS-TKT-0028"].remedy_state = RemedyState.REFUNDED
    state.classifications["LIS-TKT-0028"] = ClassificationResult(
        reservation_id="LIS-TKT-0028",
        ticket_type=TicketType.REFUND,
        safety_signals=[],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )

    state.reservations["LIS-TKT-0007"].safety_handoff = True
    state.classifications["LIS-TKT-0007"] = ClassificationResult(
        reservation_id="LIS-TKT-0007",
        ticket_type=TicketType.SAFETY,
        safety_signals=[SafetySignal.INJURY_OR_MEDICAL_NEED],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )

    # LIS-TKT-0002 stays exactly as the fixture loaded it: no classification,
    # no remedy, not handed off -- an "unresolved" ticket.

    report = build_report(state, tickets_csv_path=TICKETS_FIXTURE)

    for ticket_id in ("LIS-TKT-0001", "LIS-TKT-0002", "LIS-TKT-0007", "LIS-TKT-0028"):
        assert ticket_id in report

    assert "bed_held" in report
    assert "LST-100001" in report
    assert "refund_issued" in report
    assert "safety_hand_off" in report
    assert "unresolved" in report
    assert "no classification recorded" in report


def test_expected_outcome_is_read_from_the_tickets_csv_not_computed():
    report = build_report(state, tickets_csv_path=TICKETS_FIXTURE)

    # From tests/fixtures/tickets_fixture.csv's own expected_outcome column.
    rows = {
        line.split("|")[1].strip(): line
        for line in report.splitlines()
        if line.startswith("| LIS-TKT-")
    }
    assert rows["LIS-TKT-0001"].split("|")[-2].strip() == "rebooking"
    assert rows["LIS-TKT-0007"].split("|")[-2].strip() == "safety"
    assert rows["LIS-TKT-0028"].split("|")[-2].strip() == "refund"


def test_header_completed_count_excludes_unresolved_tickets():
    # Only LIS-TKT-0001 reaches a real decision; the other three fixture
    # tickets stay exactly as loaded -- unresolved, never classified.
    state.reservations["LIS-TKT-0001"].remedy_state = RemedyState.HELD
    state.reservations["LIS-TKT-0001"].held_listing_id = "LST-100001"
    state.classifications["LIS-TKT-0001"] = ClassificationResult(
        reservation_id="LIS-TKT-0001",
        ticket_type=TicketType.REBOOKING,
        safety_signals=[],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )

    report = build_report(state, tickets_csv_path=TICKETS_FIXTURE)

    header = report.splitlines()[2]
    assert "1 of 4 tickets completed" in header


def test_escalation_reason_appears_in_the_reason_column():
    state.reservations["LIS-TKT-0002"].remedy_state = RemedyState.REFUNDED
    state.classifications["LIS-TKT-0002"] = ClassificationResult(
        reservation_id="LIS-TKT-0002",
        ticket_type=TicketType.REBOOKING,
        safety_signals=[],
        qualifies=True,
        qualifying_condition="host_cancelled_within_30_days",
    )
    state.routing_decisions["LIS-TKT-0002"] = RoutingDecision(
        reservation_id="LIS-TKT-0002",
        destination=AgentRole.REFUND,
        decided_at=datetime.now(UTC),
        reason="no_comparable_listing",
    )

    report = build_report(state, tickets_csv_path=TICKETS_FIXTURE)

    row = next(line for line in report.splitlines() if line.startswith("| LIS-TKT-0002"))
    assert "no_comparable_listing" in row
