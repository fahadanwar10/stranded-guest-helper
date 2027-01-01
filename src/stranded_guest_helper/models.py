"""Entities and enums shared by every booking tool.

See specs/001-booking-tools-mcp-server/data-model.md for the canonical field
list and validation rules this module implements.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum


class RemedyState(str, Enum):
    """A reservation's current remedy (data-model.md Reservation.remedy_state)."""

    NONE = "none"
    HELD = "held"
    REFUNDED = "refunded"


class ListingStatus(str, Enum):
    """A listing's current availability (data-model.md OpenListing.status)."""

    AVAILABLE = "available"
    ON_HOLD = "on_hold"
    BOOKED = "booked"


class ToolOutcome(str, Enum):
    """The `status` value every tool returns (data-model.md ToolOutcome)."""

    FOUND = "found"
    NOT_FOUND = "not_found"
    OK = "ok"
    HELD = "held"
    REJECTED = "rejected"
    REFUNDED = "refunded"
    SENT = "sent"
    HANDED_OFF = "handed_off"


class TicketType(str, Enum):
    """Triage's type decision (002 data-model.md ClassificationResult.ticket_type)."""

    SAFETY = "safety"
    REBOOKING = "rebooking"
    REFUND = "refund"


class SafetySignal(str, Enum):
    """One of the five signals `classify_ticket` may find (002 data-model.md SafetySignal)."""

    INJURY_OR_MEDICAL_NEED = "injury_or_medical_need"
    THREAT_OR_VIOLENCE = "threat_or_violence"
    NOWHERE_SAFE_TO_WAIT = "nowhere_safe_to_wait"
    UNACCOMPANIED_MINOR = "unaccompanied_minor"
    STATED_FEAR_OF_PERSON = "stated_fear_of_person"


class AgentRole(str, Enum):
    """The four agent identities (002 data-model.md AgentRole)."""

    TRIAGE = "triage"
    REBOOKING = "rebooking"
    REFUND = "refund"
    HOST_MESSAGING = "host_messaging"


@dataclass
class Reservation:
    """One of the 60 stranded-guest tickets (data-model.md Reservation).

    Validation (enforced by the data loader, not repeated here):
    check_out_date > check_in_date; total_paid >= 0; nightly_price >= 0;
    bedrooms >= 0; party_size >= 1.
    """

    reservation_id: str
    check_in_date: date
    check_out_date: date
    party_size: int
    bedrooms: int
    nightly_price: Decimal
    total_paid: Decimal
    remedy_state: RemedyState = RemedyState.NONE
    held_listing_id: str | None = None
    safety_handoff: bool = False
    # 002-ticket-handling-agents additions (data-model.md Reservation extension):
    guest_message: str = ""
    guest_requested: str = ""
    host_cancelled_at: datetime | None = None
    host_last_reply_at: datetime | None = None
    guest_language: str = "en"

    @property
    def nights(self) -> int:
        return (self.check_out_date - self.check_in_date).days


@dataclass
class OpenListing:
    """One of the 450 Lisbon listings (data-model.md OpenListing).

    Validation (enforced by the data loader, not repeated here):
    available_to >= available_from; max_guests >= 1; bedrooms >= 0;
    nightly_price >= 0.
    """

    listing_id: str
    available_from: date
    available_to: date
    max_guests: int
    bedrooms: int
    nightly_price: Decimal
    status: ListingStatus
    neighborhood: str


@dataclass
class HostMessage:
    """A record of an outbound host-contact attempt (data-model.md HostMessage).

    Derived record, not looked up by any other tool; kept only for
    traceability.
    """

    reservation_id: str
    sent_at: datetime
    message: str


@dataclass
class ClassificationResult:
    """Triage's determination for one ticket (002 data-model.md ClassificationResult).

    Validation (enforced by classify_ticket, not repeated here): safety_signals
    is non-empty if and only if ticket_type == SAFETY; qualifying_condition is
    required (not None) if and only if qualifies is True.
    """

    reservation_id: str
    ticket_type: TicketType
    safety_signals: list[SafetySignal]
    qualifies: bool
    qualifying_condition: str | None


@dataclass
class RoutingDecision:
    """Where the orchestrator sends a ticket next (002 data-model.md RoutingDecision).

    Validation (enforced by route_to_agent/escalate_to_refund, not repeated
    here): destination is REBOOKING or REFUND only -- never TRIAGE and never
    HOST_MESSAGING.
    """

    reservation_id: str
    destination: AgentRole
    decided_at: datetime
    # 003-ticket-run-report addition (data-model.md RoutingDecision.reason):
    # None for a direct route_to_agent call; the escalation reason
    # ("no_comparable_listing" / "guest_declined") when set by escalate_to_refund.
    reason: str | None = None


@dataclass
class UpliftLedgerEntry:
    """One rebooking's contribution to the running incident-wide total
    (002 data-model.md UpliftLedgerEntry).
    """

    reservation_id: str
    uplift_amount: Decimal
    recorded_at: datetime


@dataclass
class HostContactRecord:
    """A host-messaging agent's attempt to reach a reservation's host, and
    whether it responded (002 data-model.md HostContactRecord).
    """

    reservation_id: str
    contacted_at: datetime
    host_responded: bool
    responded_at: datetime | None = None
