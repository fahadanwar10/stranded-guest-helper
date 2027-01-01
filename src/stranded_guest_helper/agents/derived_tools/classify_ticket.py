"""The classify_ticket derived tool. See contracts/classify_ticket.md.

Validates and records the calling (triage) agent's own judgment call; it
does not itself re-derive the classification from guest_message.
"""

from __future__ import annotations

from typing import Literal

from anthropic import beta_async_tool

from stranded_guest_helper.agents._tool_result import as_tool_result
from stranded_guest_helper.agents.allowlists import register_derived_tool
from stranded_guest_helper.models import ClassificationResult, SafetySignal, TicketType, ToolOutcome
from stranded_guest_helper.server import state

SafetySignalName = Literal[
    "injury_or_medical_need",
    "threat_or_violence",
    "nowhere_safe_to_wait",
    "unaccompanied_minor",
    "stated_fear_of_person",
]


def _rejected(reservation_id: str, reason: str) -> str:
    return as_tool_result(
        {"status": ToolOutcome.REJECTED.value, "reservation_id": reservation_id, "reason": reason}
    )


@beta_async_tool
async def classify_ticket(
    reservation_id: str,
    ticket_type: Literal["safety", "rebooking", "refund"],
    safety_signals: list[SafetySignalName],
    qualifies: bool,
    qualifying_condition: Literal[
        "host_cancelled_within_30_days", "no_working_access", "host_unreachable"
    ]
    | None = None,
) -> str:
    """Record this ticket's type, safety signals found, and qualification.

    Decide the type from what the guest describes in their message, in
    whatever language it is written in -- use their dropdown choice only as
    a tie-breaker when the message states no preference. Check for a safety
    signal before considering a request for money or a home; a safety
    signal always wins, even if the guest explicitly asked for a refund or
    a home. A ticket qualifies if it was cancelled by the host within 30
    days of check-in, has no working access, or has an unreachable host --
    any one condition is enough.

    Args:
        reservation_id: The ticket's reservation ID.
        ticket_type: "safety", "rebooking", or "refund".
        safety_signals: Which of the five safety signals were found; must
            be empty unless ticket_type is "safety".
        qualifies: Whether the ticket qualifies for rebooking support.
        qualifying_condition: Which condition qualified it; required
            when qualifies is true, omitted otherwise.
    """
    reservation = state.get_reservation(reservation_id)
    if reservation is None:
        return _rejected(reservation_id, "reservation_not_found")

    # The Literal types above are a schema hint, not an enforced guarantee --
    # OpenRouter-driven models (unlike Anthropic's native strict tool typing)
    # can still hand back a string outside the declared set (observed live:
    # a model put "no_working_access", a qualifying_condition value, into
    # safety_signals). Validate explicitly rather than let an invalid value
    # raise uncaught and take down the whole batch run.
    try:
        resolved_ticket_type = TicketType(ticket_type)
    except ValueError:
        return _rejected(reservation_id, "invalid_ticket_type")
    try:
        resolved_signals = [SafetySignal(s) for s in safety_signals]
    except ValueError:
        return _rejected(reservation_id, "invalid_safety_signal")

    is_safety = resolved_ticket_type is TicketType.SAFETY
    if is_safety and not resolved_signals:
        return _rejected(reservation_id, "safety_signals_required_for_safety_type")
    if not is_safety and resolved_signals:
        return _rejected(reservation_id, "safety_signals_must_be_empty")
    if qualifies and not qualifying_condition:
        return _rejected(reservation_id, "qualifying_condition_required")

    state.classifications[reservation_id] = ClassificationResult(
        reservation_id=reservation_id,
        ticket_type=resolved_ticket_type,
        safety_signals=resolved_signals,
        qualifies=qualifies,
        qualifying_condition=qualifying_condition,
    )

    return as_tool_result(
        {"status": "recorded", "reservation_id": reservation_id, "ticket_type": ticket_type}
    )


register_derived_tool("classify_ticket", classify_ticket)
