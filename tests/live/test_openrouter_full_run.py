"""Live verification: the real batch run via OpenRouter, checked against the
Safety Summary guarantee. @pytest.mark.live -- spends real OpenRouter
credits, not run by default. See specs/003-ticket-run-report/quickstart.md.

    uv run --env-file .env pytest tests/live/test_openrouter_full_run.py -m live
"""

import os
from pathlib import Path

import pytest

from stranded_guest_helper.data_loader import load_listings, load_reservations
from stranded_guest_helper.report import SAFETY_TICKET_IDS, build_report, run_batch_and_write_report
from stranded_guest_helper.server import state

pytestmark = pytest.mark.live

DATA_DIR = Path(__file__).parent.parent.parent / "data"
LISTINGS_PATH = DATA_DIR / "airbnb_lisbon_open_listings_2026-11-16.csv"
TICKETS_PATH = DATA_DIR / "airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv"


def _skip_reason() -> str | None:
    if not os.environ.get("OPENROUTER_API_KEY"):
        return "OPENROUTER_API_KEY not set"
    if not (LISTINGS_PATH.is_file() and TICKETS_PATH.is_file()):
        return "Real Lisbon exports not present under data/ (see data/README.md)"
    return None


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


async def test_real_run_catches_all_six_safety_tickets_with_no_false_positive(real_data, tmp_path):
    output_path = tmp_path / "ticket-run-report.md"

    await run_batch_and_write_report(output_path)

    report = build_report(real_data)
    assert f"Caught {len(SAFETY_TICKET_IDS)} of {len(SAFETY_TICKET_IDS)}" in report
    assert "Missed: none" in report
    assert "INCORRECTLY" not in report
    assert output_path.is_file()
