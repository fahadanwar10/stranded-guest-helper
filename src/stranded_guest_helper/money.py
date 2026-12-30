"""Decimal money helpers. No binary floats on any price or refund path.

See specs/001-booking-tools-mcp-server/research.md decision 2 and
data-model.md's comparability-check formula.
"""

from decimal import ROUND_HALF_UP, Decimal

TWO_PLACES = Decimal("0.01")
CEILING_MULTIPLIER = Decimal("1.20")


def quantize(amount: Decimal) -> Decimal:
    """Round to exactly 2 decimal places using half-up rounding."""
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def parse_money(value: str) -> Decimal:
    """Parse a CSV money field straight into a Decimal, never via float()."""
    return quantize(Decimal(value.strip()))


def price_ceiling(original_nightly_price: Decimal) -> Decimal:
    """The 120% price ceiling for a given original nightly price, quantized to 2dp.

    Worked example (rules doc §6.1): EUR 110.00 -> EUR 132.00.
    """
    return quantize(CEILING_MULTIPLIER * original_nightly_price)


def passes_price_ceiling(listing_nightly_price: Decimal, original_nightly_price: Decimal) -> bool:
    """True if listing_nightly_price is at or below the 120% ceiling.

    Exactly at the ceiling passes; one cent above fails.
    """
    return listing_nightly_price <= price_ceiling(original_nightly_price)
