# Derived Tool Contract: `record_host_response`

**Agents**: `HOST_MESSAGING` only | **Source**: `docs/ticket-handling-rules.md` §4.4, §3 | Spec:
FR-012

**Description shown to callers**: "Record whether the host responded to the message just sent, so
the qualification check can use it."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | |
| `host_responded` | `bool` | yes | |

## Output

```json
{"status": "recorded", "reservation_id": "LIS-TKT-0003", "host_responded": false}
```

```json
{"status": "rejected", "reservation_id": "LIS-TKT-9999", "reason": "reservation_not_found"}
```

`reason` on rejection may also be `no_contact_attempt` — this reservation's host was never
messaged this run (no prior successful `message_host` call), so there is nothing to record a
response against.

## Contract rules

- Stores a `HostContactRecord` (`data-model.md`) with `contacted_at` taken from the matching
  `message_host` call and `responded_at` set to the current time only if `host_responded` is
  `true`.
- This record, not a live wait for a reply, is what feeds the §3 qualification gate's "host
  unreachable" condition for the 4 tickets that need it — the batch does not block waiting for an
  actual host to answer; `host_responded: false` is itself the qualifying signal when it is the
  agent's honest, final answer for this run.
