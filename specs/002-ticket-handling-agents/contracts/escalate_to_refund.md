# Derived Tool Contract: `escalate_to_refund`

**Agents**: `REBOOKING` only | **Source**: `docs/ticket-handling-rules.md` §4.2, §6.4 | Spec:
FR-007

**Description shown to callers**: "Hand this ticket to the refund agent — call this when no open
listing passes every comparability test, or when the guest has already declined rebooking. Do not
call `issue_refund` yourself; you are not allowed to."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | |
| `reason` | `"no_comparable_listing" \| "guest_declined"` | yes | |

## Output

```json
{"status": "escalated", "reservation_id": "LIS-TKT-0019", "reason": "no_comparable_listing"}
```

```json
{"status": "rejected", "reservation_id": "LIS-TKT-9999", "reason": "reservation_not_found"}
```

## Contract rules

- Records a `RoutingDecision` with `destination = "refund"`, exactly as `route_to_agent` does for
  triage — this is the rebooking agent's equivalent action, since it is the one making the
  no-remedy-found call, not triage.
- MUST be called whenever `search_open_listings` returns no comparable listing for a qualifying
  reservation, or `record_guest_decline` recorded `declined: true` — the rebooking agent MUST NOT
  leave a ticket without either a hold or an escalation (rules doc §6.4 and §1's completion
  commitment).
- The rebooking agent has no `issue_refund` tool on its allowlist (`contracts/agent-allowlists.md`)
  — this tool is how it hands the ticket onward instead of ever being tempted to pay directly.
