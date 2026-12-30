"""CSV loaders for the listings export and the tickets export.

Expected columns (see specs/001-booking-tools-mcp-server/data-model.md):

- Listings CSV: listing_id, available_from, available_to, max_guests, bedrooms,
  nightly_price, status, neighborhood
- Tickets CSV: ticket_id, check_in_date, check_out_date, party_size, bedrooms,
  nightly_price, total_paid, guest_message, guest_requested, guest_language,
  host_cancelled_at, host_last_reply_at

`ticket_id` (e.g. "LIS-TKT-0001") is this feature's `Reservation.reservation_id`
-- it is the identifier every tool contract and test uses. The tickets CSV's
own `reservation_id` column (e.g. "RES-2026-10001") names the *original*
booking being rebooked/refunded, which is a different concept and is not
read here.

The remaining ticket fields (guest_name, opened_at, original_listing_id,
original_listing_title, property_type, expected_outcome, neighborhood) are
out of scope for both features and are not read here (001-booking-tools-mcp-
server spec.md Assumptions; 002-ticket-handling-agents data-model.md).
"""

from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path

from stranded_guest_helper.models import ListingStatus, OpenListing, Reservation
from stranded_guest_helper.money import parse_money


class DataLoadError(Exception):
    """Raised when a source CSV is missing, unreadable, or fails validation."""


def _parse_date(value: str) -> date:
    return date.fromisoformat(value.strip())


def _parse_optional_datetime(value: str) -> datetime | None:
    stripped = value.strip()
    return datetime.fromisoformat(stripped) if stripped else None


def load_listings(path: Path) -> dict[str, OpenListing]:
    if not path.is_file():
        raise DataLoadError(f"Open listings export not found: {path}")

    listings: dict[str, OpenListing] = {}
    try:
        with path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                listing = OpenListing(
                    listing_id=row["listing_id"].strip(),
                    available_from=_parse_date(row["available_from"]),
                    available_to=_parse_date(row["available_to"]),
                    max_guests=int(row["max_guests"]),
                    bedrooms=int(row["bedrooms"]),
                    nightly_price=parse_money(row["nightly_price"]),
                    status=ListingStatus(row["status"].strip()),
                    neighborhood=row["neighborhood"].strip(),
                )
                if listing.available_to < listing.available_from:
                    raise DataLoadError(
                        f"{path}:{row_num}: available_to before available_from "
                        f"for {listing.listing_id}"
                    )
                if listing.max_guests < 1:
                    raise DataLoadError(f"{path}:{row_num}: max_guests < 1 for {listing.listing_id}")
                if listing.bedrooms < 0:
                    raise DataLoadError(f"{path}:{row_num}: bedrooms < 0 for {listing.listing_id}")
                if listing.nightly_price < 0:
                    raise DataLoadError(
                        f"{path}:{row_num}: nightly_price < 0 for {listing.listing_id}"
                    )
                listings[listing.listing_id] = listing
    except (KeyError, ValueError) as exc:
        raise DataLoadError(f"Malformed row in {path}: {exc}") from exc

    return listings


def load_reservations(path: Path) -> dict[str, Reservation]:
    if not path.is_file():
        raise DataLoadError(f"Stranded guest tickets export not found: {path}")

    reservations: dict[str, Reservation] = {}
    try:
        with path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                reservation = Reservation(
                    reservation_id=row["ticket_id"].strip(),
                    check_in_date=_parse_date(row["check_in_date"]),
                    check_out_date=_parse_date(row["check_out_date"]),
                    party_size=int(row["party_size"]),
                    bedrooms=int(row["bedrooms"]),
                    nightly_price=parse_money(row["nightly_price"]),
                    total_paid=parse_money(row["total_paid"]),
                    guest_message=row["guest_message"],
                    guest_requested=row["guest_requested"].strip(),
                    guest_language=row["guest_language"].strip(),
                    host_cancelled_at=_parse_optional_datetime(row["host_cancelled_at"]),
                    host_last_reply_at=_parse_optional_datetime(row["host_last_reply_at"]),
                )
                if reservation.check_out_date <= reservation.check_in_date:
                    raise DataLoadError(
                        f"{path}:{row_num}: check_out_date not after check_in_date "
                        f"for {reservation.reservation_id}"
                    )
                if reservation.party_size < 1:
                    raise DataLoadError(
                        f"{path}:{row_num}: party_size < 1 for {reservation.reservation_id}"
                    )
                if reservation.bedrooms < 0:
                    raise DataLoadError(
                        f"{path}:{row_num}: bedrooms < 0 for {reservation.reservation_id}"
                    )
                if reservation.total_paid < 0 or reservation.nightly_price < 0:
                    raise DataLoadError(
                        f"{path}:{row_num}: negative price/total_paid for "
                        f"{reservation.reservation_id}"
                    )
                reservations[reservation.reservation_id] = reservation
    except (KeyError, ValueError) as exc:
        raise DataLoadError(f"Malformed row in {path}: {exc}") from exc

    return reservations
