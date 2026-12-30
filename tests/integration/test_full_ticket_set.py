"""Full-dataset regression, per quickstart.md "Full regression".

Runs generic, tool-contract-level invariants across the real Lisbon Open
Listings Export and Stranded Guest Tickets export when both are present
under data/. Skipped otherwise (the real exports are not checked into this
repository; see data/README.md).

Scope note: deciding *which* of search_open_listings/hold_booking/
issue_refund/handoff_to_safety_agent to call for a given ticket is ticket
classification and routing logic, which spec.md's Assumptions explicitly
place out of scope for this feature (that is the triage/rebooking/refund
agents' job, not these six tools'). So this test validates what these tools
alone guarantee for every real reservation and listing -- comparability
correctness (FR-004) and hold exclusivity (FR-007/SC-002) -- rather than the
full per-ticket type/outcome table in docs/ticket-handling-rules.md §10,
which requires that out-of-scope routing layer.
"""

from pathlib import Path

import pytest
from fastmcp import Client

from stranded_guest_helper.data_loader import load_listings, load_reservations
from stranded_guest_helper.server import mcp, state
from stranded_guest_helper.tools._comparability import is_comparable

DATA_DIR = Path(__file__).parent.parent.parent / "data"
LISTINGS_PATH = DATA_DIR / "airbnb_lisbon_open_listings_2026-11-16.csv"
TICKETS_PATH = DATA_DIR / "airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv"

pytestmark = pytest.mark.skipif(
    not (LISTINGS_PATH.is_file() and TICKETS_PATH.is_file()),
    reason="Real Lisbon exports not present under data/ (see data/README.md)",
)


@pytest.fixture
def real_data():
    state.listings = load_listings(LISTINGS_PATH)
    state.reservations = load_reservations(TICKETS_PATH)
    yield state


async def test_search_never_returns_a_non_comparable_listing(real_data):
    async with Client(mcp) as client:
        for reservation_id, reservation in real_data.reservations.items():
            result = await client.call_tool(
                "search_open_listings", {"reservation_id": reservation_id}
            )
            for entry in result.data["listings"]:
                listing = real_data.listings[entry["listing_id"]]
                assert is_comparable(reservation, listing), (
                    f"{reservation_id} search returned non-comparable {entry['listing_id']}"
                )


async def test_holding_every_reservations_first_comparable_listing_never_double_books(
    real_data,
):
    held_listing_ids: set[str] = set()
    async with Client(mcp) as client:
        for reservation_id in real_data.reservations:
            search = await client.call_tool(
                "search_open_listings", {"reservation_id": reservation_id}
            )
            if not search.data["listings"]:
                continue
            listing_id = search.data["listings"][0]["listing_id"]
            hold = await client.call_tool(
                "hold_booking", {"reservation_id": reservation_id, "listing_id": listing_id}
            )
            if hold.data["status"] == "held":
                assert listing_id not in held_listing_ids, (
                    f"{listing_id} held for more than one reservation"
                )
                held_listing_ids.add(listing_id)
