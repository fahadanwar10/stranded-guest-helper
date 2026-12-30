# Quickstart: Ticket-Handling Agents

Validates this feature against the acceptance scenarios in `spec.md`. See `data-model.md` for
entity shapes and `contracts/*.md` for every derived tool's exact input/output. Builds directly on
`specs/001-booking-tools-mcp-server/quickstart.md` — read that first if the booking-tools server
itself isn't already validated.

## Prerequisites

- Everything in `001-booking-tools-mcp-server/quickstart.md`'s Prerequisites, including the two
  real CSVs under `data/`.
- `anthropic[mcp]` installed (`uv sync` once `pyproject.toml` is updated by implementation).
- `ANTHROPIC_API_KEY` set (or an `ant auth login` profile active) — only needed for the live
  validation below; the fast suite makes no API calls.

## Fast suite (no API calls, run by default)

```bash
uv run pytest tests/contract tests/integration tests/unit
```

Covers, with stubbed classification results (never a live model call):

- **User Story 2 — allowlist enforcement**: `tests/contract/test_agent_allowlists.py` asserts
  `build_tools_for(role)` returns exactly the tool names `contracts/agent-allowlists.md` lists, for
  all four roles — this is the test that actually proves spec SC-003, independent of anything the
  model does.
- Every derived tool's own contract (`tests/contract/test_<tool>.py`), per its `contracts/*.md`.
- The orchestrator's routing and safety-lockout logic (`tests/integration/test_orchestrator_*.py`):
  given a scripted `ClassificationResult`/`RoutingDecision`, confirm the right next agent is
  dispatched, and confirm a reservation already flagged `safety_handoff` is never dispatched to
  any of the other three agents (spec FR-013), without needing a real classification to produce
  that flag.
- The uplift ledger's running total and overrun calculation (`tests/unit/test_uplift_ledger.py`).

## Live validation (spends real Claude Opus 5 calls — run deliberately, not in CI by default)

```bash
uv run pytest tests/live/test_full_ticket_set.py -m live
```

Runs the real orchestrator over all 60 tickets in `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`,
with live `classify_ticket` judgment calls, and checks:

### Story 1 — Classify and route every ticket

- Triage's recorded `ticket_type` for every one of the 60 tickets matches
  `docs/ticket-handling-rules.md` §12's answer key (6 safety, 34 rebooking, 20 refund), including
  all 12 tickets where `guest_requested` disagrees (spec SC-002).
- `LIS-TKT-0017` (guest message in English asking for "a new studio for tonight", dropdown
  `callback`) ends up `rebooking`, confirming the dropdown is only a tie-breaker.

### Story 2 — Forbidden tool never called

Already proven by the fast suite's `test_agent_allowlists.py`; the live run additionally logs each
agent's actual tool calls so a human can spot-check that live Claude sessions never attempt a call
outside the declared (and already-enforced) list.

### Story 3 — Rebooking secures a bed or escalates

- Every `rebooking`-typed ticket ends with exactly one `hold_booking` success or one
  `escalate_to_refund` call — never neither, never both (spec SC-001 contribution).
- The cumulative uplift ledger total is printed at the end of the run; if it exceeds EUR 9,000,
  confirm later qualifying holds still succeeded rather than stopping (spec SC-005).

### Story 4 — Refund pays exactly right

- `LIS-TKT-0028` (the `total_paid` EUR 432.00 vs. nights × price EUR 480.00 fixture) is refunded
  for exactly EUR 432.00, whether it reached the refund agent directly or via escalation.

### Story 5 — Host-messaging supports qualification

- `LIS-TKT-0003`, `LIS-TKT-0019`, `LIS-TKT-0038`, `LIS-TKT-0051` (the four `host_cancelled_at`-less
  fixtures from `docs/ticket-handling-rules.md` §3) each have a `HostContactRecord`, and none of
  the 56 tickets that already qualify via cancellation triggers an unnecessary host-messaging run.

### Final completion check

```bash
uv run pytest tests/live/test_full_ticket_set.py -m live -k completion_report
```

Confirms every one of the 60 tickets ends in exactly one of: a held listing, an issued refund, or a
safety hand-off (spec SC-001), and that all 6 of `docs/ticket-handling-rules.md` §5.2's safety
fixtures were handed off with zero subsequent refund/hold/host-message calls (spec SC-004).
