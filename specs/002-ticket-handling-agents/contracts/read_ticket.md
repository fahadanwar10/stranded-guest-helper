# Derived Tool Contract: `read_ticket`

**Agents**: `TRIAGE`, `REFUND` | **Source**: `docs/ticket-handling-rules.md` §4.1, §4.3 | Spec:
FR-003, FR-005

**Description shown to callers**: "Read a ticket's full record — the guest's message and dropdown
choice, the stay details, prices, and host-contact timestamps — by reservation ID."

## Input

| Field | Type | Required |
|---|---|---|
| `reservation_id` | `str` | yes |

## Output

### Found

```json
{
  "status": "found",
  "reservation_id": "LIS-TKT-0001",
  "guest_message": "Can you find us another studio in Alfama for the next three nights?",
  "guest_requested": "rebooking",
  "guest_language": "en",
  "check_in_date": "2026-11-16",
  "check_out_date": "2026-11-19",
  "party_size": 2,
  "bedrooms": 0,
  "nightly_price": "92.00",
  "total_paid": "276.00",
  "host_cancelled_at": "2026-11-16T08:12:00Z",
  "host_last_reply_at": null,
  "remedy_state": "none",
  "safety_handoff": false
}
```

### Not found

```json
{"status": "not_found", "reservation_id": "LIS-TKT-9999"}
```

## Contract rules

- Superset of `001-booking-tools-mcp-server`'s `lookup_reservation` output: everything that tool
  returns, plus `guest_message`, `guest_requested`, `guest_language`, `host_cancelled_at`,
  `host_last_reply_at` (`data-model.md` Reservation extension).
- `host_cancelled_at` and `host_last_reply_at` are `null` when the ticket has no recorded value —
  this is expected for several tickets (rules doc §3) and MUST NOT be treated as an error.
- Read-only: never mutates reservation state.
- `REFUND` calls this to get `total_paid` before calling `issue_refund`; `TRIAGE` calls this to get
  `guest_message` before calling `classify_ticket`.
