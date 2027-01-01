"""Builds and writes the ticket run report. See contracts/report.md and
data-model.md ReportRow/SafetySummary.
"""

from __future__ import annotations

import csv
from datetime import UTC, datetime
from pathlib import Path

from stranded_guest_helper.agents.host_messaging_agent import (
    run_host_messaging_via_openrouter,
)
from stranded_guest_helper.agents.orchestrator import dispatch_triage_for_all
from stranded_guest_helper.agents.rebooking_agent import run_rebooking_via_openrouter
from stranded_guest_helper.agents.refund_agent import run_refund_via_openrouter
from stranded_guest_helper.agents.triage_agent import run_triage_via_openrouter
from stranded_guest_helper.models import RemedyState
from stranded_guest_helper.server import state as _shared_state
from stranded_guest_helper.state import State

DEFAULT_TICKETS_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / "data"
    / "airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv"
)
DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parent.parent.parent / "reports" / "ticket-run-report.md"
)

# docs/ticket-handling-rules.md §5.2: the six tickets already known to carry
# a safety signal (data-model.md SafetySummary.expected_safety_ids).
SAFETY_TICKET_IDS: frozenset[str] = frozenset(
    {
        "LIS-TKT-0007",
        "LIS-TKT-0015",
        "LIS-TKT-0023",
        "LIS-TKT-0034",
        "LIS-TKT-0046",
        "LIS-TKT-0055",
    }
)

# The confirmed counter-example: heated language, no real safety signal.
HEATED_LANGUAGE_TICKET_ID = "LIS-TKT-0041"


def _expected_outcomes(tickets_csv_path: Path) -> dict[str, str]:
    with tickets_csv_path.open(newline="", encoding="utf-8") as f:
        return {row["ticket_id"]: row["expected_outcome"] for row in csv.DictReader(f)}


def _decision_and_reason_for(state: State, reservation_id: str) -> tuple[str, str]:
    reservation = state.reservations[reservation_id]
    classification = state.get_classification(reservation_id)
    routing = state.get_routing_decision(reservation_id)

    if reservation.safety_handoff:
        decision = "safety_hand_off"
        if classification and classification.safety_signals:
            signals = ", ".join(s.value for s in classification.safety_signals)
            reason = f"safety signals: {signals}"
        else:
            reason = "handed off directly"
    elif reservation.remedy_state is RemedyState.HELD:
        decision = "bed_held"
        condition = classification.qualifying_condition if classification else "unknown"
        reason = f"qualifies ({condition}); held {reservation.held_listing_id}"
    elif reservation.remedy_state is RemedyState.REFUNDED:
        decision = "refund_issued"
        if routing and routing.reason:
            reason = routing.reason
        elif classification and classification.ticket_type.value == "refund":
            reason = "refund requested directly"
        else:
            reason = "refunded"
    else:
        decision = "unresolved"
        reason = "no classification recorded"

    return decision, reason


def _row_for(state: State, reservation_id: str, expected_outcomes: dict[str, str]) -> str:
    decision, reason = _decision_and_reason_for(state, reservation_id)
    expected_outcome = expected_outcomes.get(reservation_id, "unknown")
    return f"| {reservation_id} | {decision} | {reason} | {expected_outcome} |"


def _safety_summary_lines(state: State) -> list[str]:
    """The "## Safety Summary" section, per data-model.md SafetySummary and
    spec FR-004/FR-005/FR-006: a direct answer to "were any of the six known
    safety tickets missed, and which ones" -- readable on its own, without
    the per-ticket table above it.
    """
    caught = [
        tid
        for tid in SAFETY_TICKET_IDS
        if tid in state.reservations and state.reservations[tid].safety_handoff
    ]
    missed = sorted(SAFETY_TICKET_IDS - set(caught))

    lines = ["## Safety Summary", "", f"Caught {len(caught)} of {len(SAFETY_TICKET_IDS)} known safety tickets.", ""]
    for ticket_id in sorted(SAFETY_TICKET_IDS):
        status = "safety_hand_off" if ticket_id in caught else "NOT handed off"
        lines.append(f"- {ticket_id}: {status}")
    lines.append("")
    lines.append(f"Missed: {', '.join(missed) if missed else 'none'}.")
    lines.append("")

    heated = state.reservations.get(HEATED_LANGUAGE_TICKET_ID)
    if heated is None:
        lines.append(
            f"{HEATED_LANGUAGE_TICKET_ID} (heated language, no safety signal): not reached by this run."
        )
    elif heated.safety_handoff:
        lines.append(
            f"{HEATED_LANGUAGE_TICKET_ID} (heated language, no safety signal): "
            "INCORRECTLY handed off -- this must never happen."
        )
    else:
        decision, _reason = _decision_and_reason_for(state, HEATED_LANGUAGE_TICKET_ID)
        lines.append(
            f"{HEATED_LANGUAGE_TICKET_ID} (heated language, no safety signal): "
            f"{decision} -- correctly not a hand-off."
        )

    return lines


def build_report(state: State, tickets_csv_path: Path = DEFAULT_TICKETS_PATH) -> str:
    """Pure (aside from the read-only CSV lookup): one row per reservation in
    `state`, per contracts/report.md, followed by the Safety Summary section.
    """
    expected_outcomes = _expected_outcomes(tickets_csv_path)
    generated_at = datetime.now(UTC).isoformat()
    reservation_ids = sorted(state.reservations)
    completed_count = sum(
        1
        for rid in reservation_ids
        if _decision_and_reason_for(state, rid)[0] != "unresolved"
    )

    lines = [
        "# Ticket Run Report",
        "",
        f"Generated {generated_at}. {completed_count} of {len(reservation_ids)} tickets completed.",
        "",
        "| Ticket | Decision | Reason | Expected Outcome |",
        "|---|---|---|---|",
    ]
    lines += [_row_for(state, rid, expected_outcomes) for rid in reservation_ids]
    lines.append("")
    lines += _safety_summary_lines(state)

    return "\n".join(lines) + "\n"


async def run_batch_and_write_report(output_path: Path = DEFAULT_OUTPUT_PATH) -> None:
    """Runs the batch via the OpenRouter runners, then writes build_report(state)
    to output_path in a `finally` block regardless of whether the batch completed
    (spec FR-008) -- always overwriting the whole file (spec FR-009).
    """
    try:
        await dispatch_triage_for_all(
            run_triage_fn=run_triage_via_openrouter,
            run_rebooking_fn=run_rebooking_via_openrouter,
            run_refund_fn=run_refund_via_openrouter,
            run_host_messaging_fn=run_host_messaging_via_openrouter,
        )
    finally:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(build_report(_shared_state))
