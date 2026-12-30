# Tool Contract: `lookup_reservation`

**Source**: `docs/ticket-handling-rules.md` §4 (listed as an allowed tool for all four agents) |
Spec: FR-012

**Description shown to callers** (drawn from the rules document): "Look up a reservation's stay
facts (dates, party size, bedrooms, prices, and current remedy/safety status) by reservation ID."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | e.g. `"LIS-TKT-0001"` |

## Output

### Found (`status: "found"`)

```json
{
  "status": "found",
  "reservation_id": "LIS-TKT-0001",
  "check_in_date": "2026-11-16",
  "check_out_date": "2026-11-18",
  "party_size": 2,
  "bedrooms": 1,
  "nightly_price": "110.00",
  "total_paid": "220.00",
  "remedy_state": "none",
  "safety_handoff": false
}
```

### Not found (`status: "not_found"`)

```json
{
  "status": "not_found",
  "reservation_id": "LIS-TKT-9999"
}
```

## Contract rules

- Never raises for an unknown `reservation_id`; returns `"not_found"` (spec FR-012, Edge Cases).
- Money fields are serialized as fixed 2-decimal-place strings (never binary floats).
- `remedy_state` and `safety_handoff` reflect the store's current values at call time, so repeated
  lookups after a hold/refund/hand-off show the updated state.
- Read-only: never mutates the store.
