"""Contract test for search_open_listings. See contracts/search_open_listings.md."""

from fastmcp import Client


async def test_returns_ok_with_only_comparable_listings(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "search_open_listings", {"reservation_id": "LIS-TKT-0001"}
        )
    assert result.data["status"] == "ok"
    assert result.data["reservation_id"] == "LIS-TKT-0001"
    returned_ids = {listing["listing_id"] for listing in result.data["listings"]}
    # LST-100002 fails the price ceiling, LST-100004/5 are on_hold/booked.
    assert returned_ids == {"LST-100001", "LST-100003"}


async def test_unknown_reservation_returns_not_found(mcp_app):
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "search_open_listings", {"reservation_id": "LIS-TKT-9999"}
        )
    assert result.data == {"status": "not_found", "reservation_id": "LIS-TKT-9999"}


async def test_never_excludes_by_neighborhood(mcp_app):
    # LST-100003 is in a different neighborhood (Baixa) from LST-100001 (Alfama)
    # but still passes every other test, so it must still be returned.
    async with Client(mcp_app) as client:
        result = await client.call_tool(
            "search_open_listings", {"reservation_id": "LIS-TKT-0001"}
        )
    returned_ids = {listing["listing_id"] for listing in result.data["listings"]}
    assert "LST-100003" in returned_ids
