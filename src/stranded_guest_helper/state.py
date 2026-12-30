"""The in-memory store shared by all six tool calls for one server run.

See specs/001-booking-tools-mcp-server/data-model.md "In-Memory Store". No
data here is persisted beyond the life of the process (spec.md Assumptions).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from stranded_guest_helper.models import (
    ClassificationResult,
    HostContactRecord,
    HostMessage,
    OpenListing,
    Reservation,
    RoutingDecision,
    UpliftLedgerEntry,
)

# docs/ticket-handling-rules.md §8: the incident-wide uplift planning budget.
UPLIFT_BUDGET = Decimal("9000.00")


@dataclass
class State:
    reservations: dict[str, Reservation] = field(default_factory=dict)
    listings: dict[str, OpenListing] = field(default_factory=dict)
    host_messages: list[HostMessage] = field(default_factory=list)
    # 002-ticket-handling-agents additions (data-model.md):
    classifications: dict[str, ClassificationResult] = field(default_factory=dict)
    routing_decisions: dict[str, RoutingDecision] = field(default_factory=dict)
    uplift_ledger: list[UpliftLedgerEntry] = field(default_factory=list)
    host_contact_records: list[HostContactRecord] = field(default_factory=list)
    # Reservation/listing pairs offer_to_guest has recorded an offer for,
    # so record_guest_decline can confirm a decline matches a real offer.
    offers: set[tuple[str, str]] = field(default_factory=set)

    def get_reservation(self, reservation_id: str) -> Reservation | None:
        return self.reservations.get(reservation_id)

    def get_listing(self, listing_id: str) -> OpenListing | None:
        return self.listings.get(listing_id)

    def get_classification(self, reservation_id: str) -> ClassificationResult | None:
        return self.classifications.get(reservation_id)

    def get_routing_decision(self, reservation_id: str) -> RoutingDecision | None:
        return self.routing_decisions.get(reservation_id)

    def latest_host_contact(self, reservation_id: str) -> HostContactRecord | None:
        matches = [r for r in self.host_contact_records if r.reservation_id == reservation_id]
        return matches[-1] if matches else None

    @property
    def cumulative_uplift(self) -> Decimal:
        total = Decimal("0.00")
        for entry in self.uplift_ledger:
            total += entry.uplift_amount
        return total

    @property
    def uplift_overrun(self) -> Decimal:
        """The amount by which cumulative uplift exceeds UPLIFT_BUDGET, floored at 0.

        Per spec FR-009: rebooking keeps going inside the per-booking ceiling
        even past this budget; this is the overrun to report, not a block.
        """
        overrun = self.cumulative_uplift - UPLIFT_BUDGET
        return overrun if overrun > 0 else Decimal("0.00")
