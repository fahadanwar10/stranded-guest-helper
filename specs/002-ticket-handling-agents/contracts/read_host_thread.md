# Derived Tool Contract: `read_host_thread`

**Agents**: `HOST_MESSAGING` only | **Source**: `docs/ticket-handling-rules.md` §4.4 | Spec:
FR-012

**Description shown to callers**: "Read what is already known about this reservation's host
contact — any prior message sent and whether the host has replied."

## Input

| Field | Type | Required |
|---|---|---|
| `reservation_id` | `str` | yes |

## Output

```json
{
  "status": "found",
  "reservation_id": "LIS-TKT-0003",
  "host_cancelled_at": null,
  "host_last_reply_at": "2026-11-14T16:22:00Z",
  "prior_contact": null
}
```

`prior_contact` is `null` until this batch's own `record_host_response` has recorded one; once
recorded, it carries that `HostContactRecord`'s fields.

## Contract rules

- Combines the ticket's historical `host_cancelled_at`/`host_last_reply_at` fields with any
  `HostContactRecord` this batch has already produced for the same reservation — the
  host-messaging agent uses this to decide whether contacting the host again is still useful
  before calling `message_host`.
- Read-only.
