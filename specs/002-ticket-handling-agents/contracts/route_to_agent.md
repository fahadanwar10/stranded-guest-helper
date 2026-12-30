# Derived Tool Contract: `route_to_agent`

**Agents**: `TRIAGE` only | **Source**: `docs/ticket-handling-rules.md` §4.1, §2.2 | Spec: FR-002,
FR-007 (triggering condition)

**Description shown to callers**: "Hand this ticket to the rebooking or refund agent, based on its
recorded type. Never call this for a ticket typed safety — hand those off directly instead."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | Must already have a recorded `ClassificationResult` |
| `destination` | `"rebooking" \| "refund"` | yes | |

## Output

### Success

```json
{"status": "routed", "reservation_id": "LIS-TKT-0001", "destination": "rebooking"}
```

### Rejected

```json
{"status": "rejected", "reservation_id": "LIS-TKT-0007", "reason": "ticket_is_safety_typed"}
```

`reason` is one of:

| Reason | Meaning |
|---|---|
| `reservation_not_found` | `reservation_id` has no matching record |
| `not_yet_classified` | `classify_ticket` has not been called for this reservation this run |
| `ticket_is_safety_typed` | The recorded `ClassificationResult.ticket_type == "safety"` — safety tickets never route, they hand off (rules doc §5.3) |

## Contract rules

- `destination` is one of exactly two values. There is no third option: host-messaging is never a
  `route_to_agent` destination (`data-model.md` RoutingDecision validation) — the orchestrator
  decides whether to run host-messaging on its own, from the ticket's raw data, before triage runs
  at all.
- On success, records a `RoutingDecision` the orchestrator reads immediately after triage's Tool
  Runner session ends, to decide which agent to dispatch next for this reservation.
- This tool does not itself start the next agent. Nothing in the triage agent's own session can
  cause the rebooking or refund agent to run — that dispatch happens in the orchestrator, outside
  any LLM call, which is also where the safety-handoff lockout (spec FR-013) is enforced at the
  routing level.
