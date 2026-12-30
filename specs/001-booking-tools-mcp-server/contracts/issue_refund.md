# Tool Contract: `issue_refund`

**Source**: `docs/ticket-handling-rules.md` §4.3, §7 (refund rules) | Spec: FR-008, FR-009, FR-011

**Description shown to callers** (drawn from the rules document): "Issue a refund for a reservation,
capped at the reservation's recorded total paid — never recomputed from nightly price and nights,
and never any amount above it. Terminal action: closes the stay. Never call this on a safety
ticket — call `handoff_to_safety_agent` first for any ticket carrying a safety signal, and never
call this tool for a reservation that has already been handed off to the safety agent. Also
forbidden if the reservation already has a hold."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | |
| `amount` | `Decimal` (2dp) | yes | Must be `> 0` and `<= reservation.total_paid` |

## Output

### Success (`status: "refunded"`)

```json
{
  "status": "refunded",
  "reservation_id": "LIS-TKT-0028",
  "amount": "432.00"
}
```

### Rejected (`status: "rejected"`)

```json
{
  "status": "rejected",
  "reservation_id": "LIS-TKT-0028",
  "reason": "amount_exceeds_total_paid"
}
```

`reason` is one of:

| Reason | Meaning |
|---|---|
| `reservation_not_found` | `reservation_id` has no matching record |
| `safety_handoff` | Reservation already handed off to safety (spec FR-011) |
| `already_has_remedy` | Reservation's `remedy_state` is already `HELD` or `REFUNDED` (spec FR-009) |
| `amount_exceeds_total_paid` | Requested `amount > reservation.total_paid` (spec FR-008) |
| `amount_not_positive` | Requested `amount <= 0` |

## Contract rules

- The cap is `reservation.total_paid` exactly as loaded from the ticket data — never
  `nightly_price * nights` (spec FR-008; rules doc §7.1 fixture `LIS-TKT-0028`: cap is EUR 432.00,
  not the EUR 480.00 that nights × nightly price would compute).
- An amount exactly equal to `total_paid` succeeds; any amount above it, even by one cent, is
  rejected (spec SC-003 mirrors the hold-side ceiling boundary rule in spirit).
- On success, sets `reservation.remedy_state = REFUNDED`. A later `hold_booking` or `issue_refund`
  call against the same reservation is rejected with `already_has_remedy` (spec FR-009).
- Checks are evaluated in this order: not-found, then `safety_handoff`, then `already_has_remedy`,
  then the amount checks.
- Never mutates anything on a rejected call.
