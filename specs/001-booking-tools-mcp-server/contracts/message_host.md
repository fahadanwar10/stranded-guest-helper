# Tool Contract: `message_host`

**Source**: `docs/ticket-handling-rules.md` §4.4 (host messaging agent), §5.3 (safety hand-off is a
stop) | Spec: FR-011, FR-013

**Description shown to callers** (drawn from the rules document): "Send a message to a reservation's
host, to establish reachability or confirm the access failure. Forbidden once the reservation has
been handed off to a safety agent — never contact a host on a safety ticket."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | |
| `message` | `str` | yes | Non-empty |

## Output

### Success (`status: "sent"`)

```json
{
  "status": "sent",
  "reservation_id": "LIS-TKT-0001"
}
```

### Rejected (`status: "rejected"`)

```json
{
  "status": "rejected",
  "reservation_id": "LIS-TKT-0023",
  "reason": "safety_handoff"
}
```

`reason` is one of:

| Reason | Meaning |
|---|---|
| `reservation_not_found` | `reservation_id` has no matching record |
| `safety_handoff` | Reservation already handed off to safety (spec FR-011, Assumptions) |
| `empty_message` | `message` is empty or whitespace-only |

## Contract rules

- Checked in this order: not-found, then `safety_handoff`, then `empty_message`.
- On success, records the attempt (reservation ID, timestamp, message content) for traceability;
  no other tool reads this record back (`data-model.md`: `HostMessage` is a derived record, not a
  shared-store entity), so recording it never blocks on, or is blocked by, another tool's state
  beyond the reservation's `safety_handoff` flag.
- Never mutates `remedy_state`; sending a host message has no effect on rebooking/refund
  eligibility.
