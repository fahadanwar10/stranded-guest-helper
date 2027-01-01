# Phase 1 Data Model: Ticket Run Report

Extends `specs/002-ticket-handling-agents/data-model.md`. Only one stored field is new; the
report itself is built read-only from existing state, computed fresh on every run.

## Extension: `RoutingDecision`

One field added:

| Field | Type | Notes |
|---|---|---|
| `reason` | `str \| None` | `None` for a direct `route_to_agent` call (the type itself is the only reason); `"no_comparable_listing"` or `"guest_declined"` when written by `escalate_to_refund`, carrying the value that tool already receives as an argument |

**Validation**: unchanged from `002` — `destination` is still `REBOOKING` or `REFUND` only. No new
validation rule attaches to `reason`; it is informational, not a gate.

## New (derived, not stored): `ReportRow`

Built once per reservation when the report is generated, by reading the existing `Reservation`,
`ClassificationResult`, and `RoutingDecision` for that `reservation_id` out of `state` — never
stored back into `state` itself.

| Field | Type | Derived from |
|---|---|---|
| `reservation_id` | `str` | the reservation itself |
| `decision` | `str` | `Reservation.safety_handoff` → `"safety_hand_off"`; else `Reservation.remedy_state` → `"bed_held"` / `"refund_issued"` / `"unresolved"` |
| `reason` | `str` | assembled from whichever of these applies: `ClassificationResult.safety_signals` (safety), `ClassificationResult.qualifying_condition` + `Reservation.held_listing_id` (a hold), `RoutingDecision.reason` if set (an escalation), or `"refund requested directly"` (a direct `refund`-typed ticket); `"no classification recorded"` if a ticket was never reached |
| `expected_outcome` | `str` | read from the tickets CSV's own `expected_outcome` column (not currently loaded by `001`'s loader — this feature reads it directly from the CSV file, the same way `tests/live/test_full_ticket_set.py` already does, rather than adding it to the shared `Reservation` model, since nothing else needs it) |

## New (derived, not stored): `SafetySummary`

Built once per run, over the fixed six-ticket answer key the spec names.

| Field | Type | Notes |
|---|---|---|
| `expected_safety_ids` | `frozenset[str]` | the fixed six: `LIS-TKT-0007`, `LIS-TKT-0015`, `LIS-TKT-0023`, `LIS-TKT-0034`, `LIS-TKT-0046`, `LIS-TKT-0055` (spec FR-004) |
| `caught` | `list[str]` | the subset of `expected_safety_ids` whose `Reservation.safety_handoff` is `True` |
| `missed` | `list[str]` | `expected_safety_ids - caught`; empty when every one was caught |
| `heated_language_ticket_checked` | `bool` | whether `LIS-TKT-0041` was reached by the run at all, so the report can say "confirmed not a hand-off" rather than silently having nothing to say if that ticket somehow didn't complete |
| `heated_language_false_positive` | `bool` | `True` only if `LIS-TKT-0041`'s `Reservation.safety_handoff` came back `True` — the one outcome spec FR-006 says must never happen |
