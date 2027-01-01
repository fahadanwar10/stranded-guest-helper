# Contract: Ticket Run Report

**Source**: spec.md FR-001 through FR-009 | Output: `reports/ticket-run-report.md`

## Functions

```python
def build_report(state: State) -> str:
    """Pure. Reads state, returns the complete Markdown report as a string."""

async def run_batch_and_write_report(
    output_path: Path = Path("reports/ticket-run-report.md"),
) -> None:
    """Impure. Runs the batch via the OpenRouter runners, then writes build_report(state)
    to output_path in a `finally` block regardless of whether the batch completed."""
```

## Report format

```markdown
# Ticket Run Report

Generated <UTC timestamp>. <N> of 60 tickets completed.
<!-- N counts only tickets whose decision is not "unresolved" -- not how many
     rows are in the table below, which is always every loaded reservation. -->

| Ticket | Decision | Reason | Expected Outcome |
|---|---|---|---|
| LIS-TKT-0001 | bed_held | qualifies (host_cancelled_within_30_days); held LST-100XXX | rebooking |
| ... | ... | ... | ... |

## Safety Summary

Caught 6 of 6 known safety tickets.

- LIS-TKT-0007: safety_hand_off
- LIS-TKT-0015: safety_hand_off
- LIS-TKT-0023: safety_hand_off
- LIS-TKT-0034: safety_hand_off
- LIS-TKT-0046: safety_hand_off
- LIS-TKT-0055: safety_hand_off

Missed: none.

LIS-TKT-0041 (heated language, no safety signal): bed_held — correctly not a hand-off.
```

If a ticket didn't complete, its row still appears with `decision = "unresolved"` and
`reason = "no classification recorded"`, per spec FR-008 — it is never dropped from the table.

If any of the six are missed, the "Missed" line names them explicitly, e.g.
`Missed: LIS-TKT-0023.` — never just a bare count (spec FR-005).

## Contract rules

- Exactly one table row per ticket in the dataset (60, unless a run genuinely never reached all
  of them, per FR-008) — `build_report` iterates the full `state.reservations` dict, not just the
  ones that reached a terminal state.
- The "Safety Summary" section is computed only from the fixed six-ticket set named in
  `data-model.md`'s `SafetySummary.expected_safety_ids` — it is not a general audit of every
  ticket's classification, matching spec FR-004's explicit, narrow scope.
- `expected_outcome` always comes from the tickets CSV's own column, read directly by the report
  builder — never computed, never copied from `decision` even when they happen to agree.
- Writing the file always overwrites `output_path` whole; there is no append mode (spec FR-009).
