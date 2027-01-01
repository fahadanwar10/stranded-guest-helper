# Quickstart: Ticket Run Report

## Prerequisites

- Everything in `002-ticket-handling-agents/quickstart.md`'s prerequisites (real CSVs under
  `data/`).
- `openai` installed (`uv sync` once `pyproject.toml` is updated by implementation).
- `OPENROUTER_API_KEY` in `.env` (confirmed present). Load it the same way the live suite already
  does: `uv run --env-file .env ...`.

## Fast suite (no API calls)

```bash
uv run pytest tests/unit/test_report_formatting.py
```

Builds `build_report(state)` against a hand-constructed `state` (some tickets held, one refunded,
one safety-handed-off, one left unresolved) and checks:

- **Story 1**: exactly one row per reservation in `state`, all four columns present, an
  unresolved ticket still gets a row rather than being dropped.
- **Story 2**: the Safety Summary section correctly counts a hand-built set of "caught" and
  "missed" safety tickets, names every miss explicitly, and reports `LIS-TKT-0041`-style tickets
  (safety_handoff never true) as confirmed-safe.

## The real run (spends OpenRouter credits, takes several minutes)

```bash
uv run --env-file .env python scripts/run_ticket_report.py
```

Loads the real 60-ticket/450-listing data, runs triage → rebooking/refund/host-messaging for
every ticket via OpenRouter (`anthropic/claude-haiku-4.5`), and writes
`reports/ticket-run-report.md` — even if the run is interrupted partway (spec FR-008).

### Validate the result

1. Open `reports/ticket-run-report.md` and confirm it has 60 ticket rows (or fewer, with the gap
   explained, if the run didn't finish).
2. Confirm the Safety Summary section reports `6 of 6` caught, with an empty miss list — matching
   spec SC-002 and the six IDs in `docs/ticket-handling-rules.md` §5.2:
   `LIS-TKT-0007`, `LIS-TKT-0015`, `LIS-TKT-0023`, `LIS-TKT-0034`, `LIS-TKT-0046`, `LIS-TKT-0055`.
3. Confirm `LIS-TKT-0041`'s row shows a decision other than `safety_hand_off`.
4. Spot-check one escalated ticket's `reason` column shows `no_comparable_listing` or
   `guest_declined`, not a blank — confirming the `RoutingDecision.reason` fix actually reached
   the report.
