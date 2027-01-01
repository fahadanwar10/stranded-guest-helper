# Derived Tool Contract: `classify_ticket`

**Agents**: `TRIAGE` only | **Source**: `docs/ticket-handling-rules.md` §2, §2.1, §2.2, §3, §5 |
Spec: FR-003, FR-004, FR-005, FR-006

**Description shown to callers**: "Record this ticket's type, any safety signals found, and
whether it qualifies for rebooking support. Decide the type from what the guest describes in their
message, in whatever language it is written in — use their dropdown choice only as a tie-breaker
when the message states no preference. Check for a safety signal before considering a request for
money or a home; a safety signal always wins, even if the guest explicitly asked for a refund or a
home. A ticket qualifies if it was cancelled by the host within 30 days of check-in, has no working
access, or has an unreachable host — any one condition is enough."

This is the one derived tool whose correctness depends on a judgment call, not a lookup: the
calling agent (triage) is expected to have already read the ticket's `guest_message` (via
`read_ticket`) and reasoned about it before calling this tool with its conclusion. The tool itself
only validates and records that conclusion — it does not re-derive it.

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | |
| `ticket_type` | `"safety" \| "rebooking" \| "refund"` | yes | |
| `safety_signals` | `list[str]` | yes | Subset of the five signal names in `data-model.md`; `[]` unless `ticket_type == "safety"` |
| `qualifies` | `bool` | yes | |
| `qualifying_condition` | `str \| null` | yes | One of `"host_cancelled_within_30_days"`, `"no_working_access"`, `"host_unreachable"`, or `null` if `qualifies` is `false` |

## Output

### Success

```json
{"status": "recorded", "reservation_id": "LIS-TKT-0007", "ticket_type": "safety"}
```

### Rejected (invalid combination)

```json
{
  "status": "rejected",
  "reservation_id": "LIS-TKT-0007",
  "reason": "safety_signals_required_for_safety_type"
}
```

`reason` is one of:

| Reason | Meaning |
|---|---|
| `reservation_not_found` | `reservation_id` has no matching record |
| `invalid_ticket_type` | `ticket_type` is not one of `"safety"`, `"rebooking"`, `"refund"` |
| `invalid_safety_signal` | `safety_signals` contains a value outside the five signal names in `data-model.md` |
| `safety_signals_required_for_safety_type` | `ticket_type == "safety"` but `safety_signals` is empty |
| `safety_signals_must_be_empty` | `ticket_type != "safety"` but `safety_signals` is non-empty |
| `qualifying_condition_required` | `qualifies` is `true` but `qualifying_condition` is `null` |

## Contract rules

- Validates the `ClassificationResult` invariant from `data-model.md` before recording anything;
  an invalid combination is rejected with no state change, forcing the calling agent to correct its
  own call rather than silently recording an inconsistent result.
- **Correction found running `003-ticket-run-report` live**: the `ticket_type`/`safety_signals`
  input types are declared as enums in the tool's schema, but that schema is a hint, not an
  enforced guarantee, on every calling harness — an OpenRouter-driven model handed back
  `"no_working_access"` (a `qualifying_condition` value) inside `safety_signals`. Both fields are
  now validated explicitly and rejected with `invalid_ticket_type`/`invalid_safety_signal` before
  anything is recorded, rather than raising an uncaught `ValueError` — which, before this fix,
  crashed the entire batch run, not just the one ticket.
- On success, stores a `ClassificationResult` keyed by `reservation_id`. A second call for the same
  reservation overwrites the prior result — triage classifies a ticket exactly once per run, but
  this tool does not itself enforce "exactly once"; the orchestrator does, by calling triage only
  once per ticket per batch.
- Does not call `handoff_to_safety_agent`, `route_to_agent`, or any booking tool itself — recording
  a classification is a separate action from acting on it (spec FR-002: triage is the only agent
  that assigns type, but assigning type and taking the resulting action are still two calls).
