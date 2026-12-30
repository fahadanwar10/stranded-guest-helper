# Derived Tool Contract: `offer_to_guest`

**Agents**: `REBOOKING` only | **Source**: `docs/ticket-handling-rules.md` §4.2 | Spec: FR-007

**Description shown to callers**: "Record that a comparable listing has been offered to the guest,
before holding it."

## Input

| Field | Type | Required |
|---|---|---|
| `reservation_id` | `str` | yes |
| `listing_id` | `str` | yes |

## Output

```json
{"status": "offered", "reservation_id": "LIS-TKT-0001", "listing_id": "LST-100042"}
```

```json
{"status": "rejected", "reservation_id": "LIS-TKT-9999", "listing_id": "LST-100042", "reason": "reservation_not_found"}
```

## Contract rules

- Record-only: does not call `hold_booking` itself and does not check comparability itself (the
  rebooking agent calls `check_comparability` first, separately).
- Exists so `record_guest_decline` has something concrete to reference — a decline is recorded
  against a specific prior offer, not against the ticket in the abstract.
