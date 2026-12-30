# Tool Contract: `hold_booking`

**Source**: `docs/ticket-handling-rules.md` §4.2, §6 (comparability), §6.3 (exclusivity) | Spec:
FR-003, FR-006, FR-007, FR-009, FR-011

**Description shown to callers** (drawn from the rules document): "Hold a specific open listing
against a reservation. Terminal action: re-checks every comparability test at the moment of the
hold, fails if the listing is no longer available, and marks it unavailable to every other
reservation on success. Never call this on a safety ticket — call `handoff_to_safety_agent` first
for any ticket carrying a safety signal, and never call this tool for a reservation that has
already been handed off to the safety agent. Also forbidden if the reservation already has a
refund."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | |
| `listing_id` | `str` | yes | |

## Output

### Success (`status: "held"`)

```json
{
  "status": "held",
  "reservation_id": "LIS-TKT-0001",
  "listing_id": "LST-100042",
  "nightly_price": "132.00"
}
```

### Rejected (`status: "rejected"`)

```json
{
  "status": "rejected",
  "reservation_id": "LIS-TKT-0001",
  "listing_id": "LST-100042",
  "reason": "listing_unavailable"
}
```

`reason` is one of:

| Reason | Meaning |
|---|---|
| `reservation_not_found` | `reservation_id` has no matching record |
| `listing_not_found` | `listing_id` has no matching record |
| `safety_handoff` | Reservation already handed off to safety (spec FR-011) |
| `already_has_remedy` | Reservation's `remedy_state` is already `HELD` or `REFUNDED` (spec FR-009) |
| `listing_unavailable` | Listing's `status` is not `AVAILABLE` at hold time |
| `not_comparable` | Listing fails a §6 test (dates, guests, bedrooms, or price ceiling) |

## Contract rules

- Re-runs `is_comparable(reservation, listing)` (`data-model.md`) against the listing's **current**
  state; never trusts a prior `search_open_listings` result (spec FR-006).
- On success, atomically: sets `listing.status = ON_HOLD`, sets
  `reservation.remedy_state = HELD`, sets `reservation.held_listing_id = listing_id`. A second
  `hold_booking` call against the same `listing_id` — concurrent or sequential — observes
  `status != AVAILABLE` and is rejected with `listing_unavailable` (spec FR-007, SC-002).
- Checks are evaluated in this order so the reason is specific: not-found checks, then
  `safety_handoff`, then `already_has_remedy`, then `listing_unavailable`, then `not_comparable`.
- Never mutates anything on a rejected call.
