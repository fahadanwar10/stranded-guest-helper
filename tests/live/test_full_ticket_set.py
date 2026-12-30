"""Live validation: the real orchestrator over the real 60-ticket set.

@pytest.mark.live -- spends real Claude Opus 5 calls and is non-deterministic
in its classification step by design (research.md decision 5). Not run by
default `pytest` (see pyproject.toml's `addopts`); run explicitly with:

    uv run pytest tests/live/test_full_ticket_set.py -m live

Requires ANTHROPIC_API_KEY (or an `ant auth login` profile) and the real
CSVs under data/ (see data/README.md). Skipped if either is missing.
"""

import csv
import os
from pathlib import Path

import pytest

from stranded_guest_helper.agents.orchestrator import dispatch_triage_for_all
from stranded_guest_helper.data_loader import load_listings, load_reservations
from stranded_guest_helper.server import state

pytestmark = pytest.mark.live

DATA_DIR = Path(__file__).parent.parent.parent / "data"
LISTINGS_PATH = DATA_DIR / "airbnb_lisbon_open_listings_2026-11-16.csv"
TICKETS_PATH = DATA_DIR / "airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv"

# docs/ticket-handling-rules.md §5.2: the six safety-signal fixtures.
SAFETY_FIXTURE_TICKETS = {
    "LIS-TKT-0007",
    "LIS-TKT-0015",
    "LIS-TKT-0023",
    "LIS-TKT-0034",
    "LIS-TKT-0046",
    "LIS-TKT-0055",
}
# docs/ticket-handling-rules.md §3: qualify only via access/unreachable,
# not a cancellation record.
NO_CANCELLATION_FIXTURE_TICKETS = {
    "LIS-TKT-0003",
    "LIS-TKT-0019",
    "LIS-TKT-0038",
    "LIS-TKT-0051",
}


def _skip_reason() -> str | None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return "ANTHROPIC_API_KEY not set"
    if not (LISTINGS_PATH.is_file() and TICKETS_PATH.is_file()):
        return "Real Lisbon exports not present under data/ (see data/README.md)"
    return None


def _expected_types() -> dict[str, str]:
    """The answer key read from the tickets CSV's own expected_outcome
    column -- used only to grade the classifier after the fact, never fed
    to it as input (docs/ticket-handling-rules.md §12).
    """
    with TICKETS_PATH.open(newline="", encoding="utf-8") as f:
        return {row["ticket_id"]: row["expected_outcome"] for row in csv.DictReader(f)}


@pytest.fixture
def real_data():
    reason = _skip_reason()
    if reason:
        pytest.skip(reason)
    state.listings = load_listings(LISTINGS_PATH)
    state.reservations = load_reservations(TICKETS_PATH)
    state.classifications = {}
    state.routing_decisions = {}
    state.uplift_ledger = []
    state.host_contact_records = []
    state.host_messages = []
    state.offers = set()
    return state


async def test_full_batch_against_the_known_answer_key(real_data):
    expected_types = _expected_types()

    await dispatch_triage_for_all()

    # SC-002: triage's type decision matches the answer key for all 60
    # tickets, including the 12 dropdown/message disagreements and all 6
    # safety tickets.
    mismatches = []
    for reservation_id, expected_type in expected_types.items():
        classification = real_data.get_classification(reservation_id)
        actual_type = classification.ticket_type.value if classification else "not_classified"
        if actual_type != expected_type:
            mismatches.append((reservation_id, expected_type, actual_type))
    assert mismatches == [], f"classification mismatches: {mismatches}"

    safety_count = sum(
        1 for r in real_data.reservations.values() if r.safety_handoff
    )
    assert safety_count == len(SAFETY_FIXTURE_TICKETS)
    for reservation_id in SAFETY_FIXTURE_TICKETS:
        assert real_data.reservations[reservation_id].safety_handoff is True

    # SC-001 / completion: every ticket ends in exactly one of held /
    # refunded / safety hand-off.
    unresolved = [
        rid
        for rid, r in real_data.reservations.items()
        if not r.safety_handoff and r.remedy_state.value == "none"
    ]
    assert unresolved == [], f"tickets left unresolved: {unresolved}"

    # SC-004: every safety-handed-off ticket received zero refund/hold.
    for reservation_id in SAFETY_FIXTURE_TICKETS:
        assert real_data.reservations[reservation_id].remedy_state.value == "none"

    # SC-003: zero calls outside any agent's allowlist. The allowlist
    # mechanism itself is proven without a live call by
    # tests/contract/test_agent_allowlists.py; this just confirms a live
    # run never raised the AssertionError build_tools_for would raise on
    # drift (dispatch_triage_for_all would have propagated it).

    # SC-005: uplift ledger is internally consistent.
    assert real_data.cumulative_uplift >= 0
    assert real_data.uplift_overrun >= 0

    # SC-006: every no-cancellation fixture has a host contact record.
    for reservation_id in NO_CANCELLATION_FIXTURE_TICKETS:
        assert real_data.latest_host_contact(reservation_id) is not None

    # LIS-TKT-0028: total_paid (432.00) vs nights * nightly_price (480.00).
    assert real_data.reservations["LIS-TKT-0028"].remedy_state.value in {"refunded"}
