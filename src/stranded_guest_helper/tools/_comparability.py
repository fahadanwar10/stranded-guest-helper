"""Shared comparability predicate used by search_open_listings and hold_booking.

See specs/001-booking-tools-mcp-server/data-model.md "Comparability check".
"""

from stranded_guest_helper.models import ListingStatus, OpenListing, Reservation
from stranded_guest_helper.money import passes_price_ceiling


def is_comparable(reservation: Reservation, listing: OpenListing) -> bool:
    return (
        listing.available_from <= reservation.check_in_date
        and listing.available_to >= reservation.check_out_date
        and listing.max_guests >= reservation.party_size
        and listing.bedrooms >= reservation.bedrooms
        and listing.status is ListingStatus.AVAILABLE
        and passes_price_ceiling(listing.nightly_price, reservation.nightly_price)
    )
