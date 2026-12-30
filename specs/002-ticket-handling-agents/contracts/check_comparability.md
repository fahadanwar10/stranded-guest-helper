# Derived Tool Contract: `check_comparability`

**Agents**: `REBOOKING` only | **Source**: `docs/ticket-handling-rules.md` §4.2, §6 | Spec: FR-007

**Description shown to callers**: "Check whether a specific open listing is comparable to this
reservation's remaining stay — the same test `search_open_listings` and `hold_booking` already
apply."

A thin wrapper, not a re-implementation: it calls `001-booking-tools-mcp-server`'s own
`is_comparable(reservation, listing)` predicate directly, so the comparability rule is defined in
exactly one place in the codebase.

## Input

| Field | Type | Required |
|---|---|---|
| `reservation_id` | `str` | yes |
| `listing_id` | `str` | yes |

## Output

```json
{"status": "ok", "reservation_id": "LIS-TKT-0001", "listing_id": "LST-100042", "comparable": true}
```

```json
{"status": "rejected", "reservation_id": "LIS-TKT-0001", "listing_id": "LST-999999", "reason": "listing_not_found"}
```

`reason` on rejection is `reservation_not_found` or `listing_not_found`; there is no third
rejection reason, because an unrecognized pair is the only way this check itself can fail — a
`false` comparability result is a normal, successful answer (`status: "ok"`), not a rejection.

## Contract rules

- Pure function of the reservation's and listing's *current* state — the same re-check-at-hold-time
  rule `hold_booking` already follows (`001-booking-tools-mcp-server` FR-006), since the rebooking
  agent may call this once per candidate listing before deciding which one to hold.
- Never mutates anything; `hold_booking` still performs its own comparability re-check at the
  moment of the hold regardless of what this tool returned a moment earlier (no result from this
  tool is ever trusted in place of that check).
