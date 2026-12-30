"""Integration test: the 120% price-ceiling boundary, exact decimal arithmetic.

See spec.md SC-001 and docs/ticket-handling-rules.md §6.1 (EUR 110.00 -> ceiling
EUR 132.00: EUR 132.00 passes, EUR 132.01 fails). Exercised through both
search_open_listings (filtering) and hold_booking (re-check at hold time).
"""

from fastmcp import Client


async def test_search_includes_exact_ceiling_and_excludes_one_cent_above(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "search_open_listings", {"reservation_id": "LIS-TKT-0001"}
        )
    returned = {listing["listing_id"]: listing for listing in result.data["listings"]}
    assert "LST-100001" in returned  # priced at exactly EUR 132.00
    assert returned["LST-100001"]["nightly_price"] == "132.00"
    assert "LST-100002" not in returned  # priced at EUR 132.01, one cent above


async def test_hold_passes_at_ceiling_and_fails_one_cent_above(mcp_app):
    # Both holds are attempted against the same reservation (LIS-TKT-0001,
    # original nightly_price EUR 110.00, ceiling EUR 132.00) so the only
    # variable is the listing's own price. Try the one-cent-above listing
    # first so an earlier success can't consume the reservation's one remedy.
    async with Client(mcp_app) as client:
        above_ceiling = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100002"}
        )
        at_ceiling = await client.call_tool(
            "hold_booking", {"reservation_id": "LIS-TKT-0001", "listing_id": "LST-100001"}
        )

    assert above_ceiling.data["status"] == "rejected"
    assert above_ceiling.data["reason"] == "not_comparable"
    assert at_ceiling.data["status"] == "held"
