# Tool Contract: `search_open_listings`

**Source**: `docs/ticket-handling-rules.md` §4.2 (rebooking agent), §6 (comparability tests) |
Spec: FR-003, FR-004, FR-005

**Description shown to callers** (drawn from the rules document): "Search the Lisbon Open Listings
Export for listings that are currently available and comparable to a reservation's remaining stay:
full date coverage, enough guests and bedrooms, and priced at or under 120% of the original nightly
price. Neighbourhood is never a filter, only a preference."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | Must exist in the reservation store |

## Output

### Reservation found (`status: "ok"`)

```json
{
  "status": "ok",
  "reservation_id": "LIS-TKT-0001",
  "listings": [
    {
      "listing_id": "LST-100042",
      "nightly_price": "132.00",
      "bedrooms": 1,
      "max_guests": 3,
      "neighborhood": "Alfama"
    }
  ]
}
```
`listings` may be `[]` if nothing passes (spec Edge Cases: "no comparable listing" is a normal,
clearly-labeled empty result, not an error). Product decision: every Lisbon neighbourhood is
treated as equivalent, so there is no same/neighbouring-neighbourhood ordering preference to apply
among otherwise-equal candidates (spec FR-005 still holds: neighbourhood is never a filter).
Entries are ordered deterministically by `listing_id`.

### Reservation not found (`status: "not_found"`)

```json
{
  "status": "not_found",
  "reservation_id": "LIS-TKT-9999"
}
```

## Contract rules

- Every returned listing independently satisfies `is_comparable(reservation, listing)`
  (`data-model.md`): `available_from <= check_in_date`, `available_to >= check_out_date`,
  `max_guests >= party_size`, `bedrooms >= reservation.bedrooms`, `status == AVAILABLE`,
  `nightly_price <= 1.20 * reservation.nightly_price` (quantized to 2dp, exact decimal).
- A listing priced at exactly the 120% ceiling is included; one cent above is excluded (spec SC-001,
  rules doc §6.1 worked example).
- Reads only the in-memory store populated at server start; never blocks waiting on the load (the
  server does not accept tool calls until the start-up load has completed — see `quickstart.md`).
- Read-only: never mutates listing or reservation state.
