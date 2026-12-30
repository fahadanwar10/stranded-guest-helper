"""The search_open_listings tool. See contracts/search_open_listings.md."""

from stranded_guest_helper.models import ToolOutcome
from stranded_guest_helper.server import mcp, state
from stranded_guest_helper.tools._comparability import is_comparable

DESCRIPTION = (
    "Search the Lisbon Open Listings Export for listings that are currently "
    "available and comparable to a reservation's remaining stay: full date "
    "coverage, enough guests and bedrooms, and priced at or under 120% of "
    "the original nightly price. Neighbourhood is never a filter, only a "
    "preference."
)


@mcp.tool(description=DESCRIPTION)
def search_open_listings(reservation_id: str) -> dict:
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return {"status": ToolOutcome.NOT_FOUND.value, "reservation_id": reservation_id}

    # NOTE: docs/ticket-handling-rules.md §6 prefers same/neighbouring
    # neighbourhood matches among otherwise-passing listings. Product
    # decision: every Lisbon neighbourhood is treated as equivalent for this
    # purpose (all areas count as "the same neighbourhood"), so there is no
    # ordering preference to apply -- every passing listing is an equally
    # valid neighbourhood match. Results are therefore ordered
    # deterministically by listing_id. Neighbourhood is still never used to
    # exclude a listing (spec FR-005).
    passing = [
        listing for listing in state.listings.values() if is_comparable(reservation, listing)
    ]
    passing.sort(key=lambda listing: listing.listing_id)

    return {
        "status": ToolOutcome.OK.value,
        "reservation_id": reservation_id,
        "listings": [
            {
                "listing_id": listing.listing_id,
                "nightly_price": str(listing.nightly_price),
                "bedrooms": listing.bedrooms,
                "max_guests": listing.max_guests,
                "neighborhood": listing.neighborhood,
            }
            for listing in passing
        ],
    }
