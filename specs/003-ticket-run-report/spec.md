# Feature Specification: Ticket Run Report

**Feature Branch**: `003-ticket-run-report`

**Created**: 2026-12-31

**Status**: Draft

**Input**: User description: "call `handoff_to_safety_agent` first for any ticket carrying a
safety signal. tickets that indicate safety are LIS-TKT-0055, LIS-TKT-0046, LIS-TKT-0034,
LIS-TKT-0023, LIS-TKT-0015, LIS-TKT-0007 and a ticket which only has heated words but no safety
concern is LIS-TKT-0041. run all 60 tickets and save a results report in the repo. For each
ticket it should show the ticket ID, the agents' decision, the reason, and your expected_outcome
label. End with a count of safety tickets caught or missed, and list any misses."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Review a full batch run without re-running anything (Priority: P1)

Someone checking whether the ticket-handling system behaved correctly across the whole 16
November 2026 incident opens one saved file and sees, for every one of the 60 tickets, what the
system decided, why, and what the known-correct outcome was — without re-running the batch or
digging through test output.

**Why this priority**: A result that only exists in a terminal scrollback or a test's pass/fail
line can't be reviewed later, shared, or compared ticket-by-ticket. The whole point of this
feature is a durable, readable record of one run.

**Independent Test**: Run the batch once, then open the saved file with the batch process closed
and confirm every ticket's row is readable on its own, with no other file needed to make sense of
it.

**Acceptance Scenarios**:

1. **Given** a completed run of all 60 tickets, **When** the report is opened, **Then** it
   contains exactly 60 rows, each naming a ticket ID, the decision reached for it, the reason for
   that decision, and that ticket's expected-outcome label.
2. **Given** the report already exists from an earlier run, **When** the batch is run again,
   **Then** the report reflects the new run's results, not a mix of old and new rows.
3. **Given** a run that stops partway through (for example, an interrupted batch), **When** the
   report is produced, **Then** it still names every ticket that did complete, and makes clear
   which ones, if any, did not — it never discards what was already decided.

---

### User Story 2 - Confirm the safety override caught every known case (Priority: P1)

A reviewer needs a direct answer to one question: of the tickets everyone already knows carry a
safety signal, did the system actually hand every one of them to a live safety agent — and did it
avoid wrongly flagging a ticket that merely uses strong language but describes no real safety
concern?

**Why this priority**: A missed safety signal is the single worst failure this system can have.
This is the one check that has to be impossible to miss when looking at the report.

**Independent Test**: Read only the report's closing summary — without reading any per-ticket
row — and get a complete, correct answer to "were any of the known safety tickets missed, and
which ones."

**Acceptance Scenarios**:

1. **Given** the six tickets already known to carry a safety signal (`LIS-TKT-0007`,
   `LIS-TKT-0015`, `LIS-TKT-0023`, `LIS-TKT-0034`, `LIS-TKT-0046`, `LIS-TKT-0055`), **When** the
   report's closing summary is read, **Then** it states how many of those six ended in a safety
   hand-off.
2. **Given** `LIS-TKT-0041`, a ticket known to use heated language but describe no real safety
   concern, **When** the report is reviewed, **Then** its row shows a decision other than a
   safety hand-off, and it is never counted among the safety tickets in the summary.
3. **Given** any of the six known safety tickets did not end in a hand-off, **When** the report's
   closing summary is read, **Then** that ticket's ID is explicitly listed as a miss — the summary
   never just reports a count with no way to identify which ticket it refers to.

---

### Edge Cases

- A ticket's recorded decision disagrees with its own expected-outcome label, but it isn't one of
  the six known safety tickets — the per-ticket row still shows both values side by side, so the
  disagreement is visible even though it isn't called out in the safety-specific summary.
- The run can't reach every ticket (for example, the underlying service runs out of capacity
  partway through) — the report still gets written for whatever did complete, rather than no
  report being produced at all.
- Running the report a second time back to back — the newer run's file does not silently merge
  with or get confused for the older one.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST run all 60 tickets in the incident's dataset through the
  ticket-handling decision process and record, for each ticket, the decision that was reached for
  it (a held booking, an issued refund, or a safety hand-off) and the reason behind that decision.
- **FR-002**: For each ticket, the report MUST show, side by side: the ticket's ID, the decision
  reached, the reason for that decision, and the ticket's own expected-outcome label from the
  dataset's existing answer key.
- **FR-003**: The report MUST be saved as a file within the project repository, not only shown in
  a terminal or captured only in automated-test output, so it can be opened and read later without
  re-running anything.
- **FR-004**: The report MUST end with a summary that states exactly how many of the six tickets
  already known to carry a safety signal (`LIS-TKT-0007`, `LIS-TKT-0015`, `LIS-TKT-0023`,
  `LIS-TKT-0034`, `LIS-TKT-0046`, `LIS-TKT-0055`) ended in a safety hand-off, out of the six.
- **FR-005**: If any of those six tickets did not end in a safety hand-off, the report MUST list
  that ticket's ID explicitly in the summary; if none were missed, the summary MUST say so
  plainly rather than omitting the point.
- **FR-006**: The report MUST confirm, specifically, that `LIS-TKT-0041` — known to use heated
  language without describing a real safety concern — did not end in a safety hand-off, and MUST
  NOT count it toward the safety-ticket summary either way.
- **FR-007**: The expected-outcome label shown for each ticket MUST come from the dataset's own
  existing answer-key field, never recomputed or guessed by this feature.
- **FR-008**: If the run does not reach every ticket, the report MUST still be produced for
  whichever tickets did complete, and MUST make clear which tickets, if any, did not.
- **FR-009**: Running the report again MUST produce a report reflecting that new run, without
  silently merging its results with an earlier run's report.

### Key Entities

- **Run Report**: The saved record of one batch run — one row per ticket (ticket ID, decision,
  reason, expected-outcome label), plus a closing summary of the six known safety tickets' outcomes
  and any misses.
- **Known Safety Ticket**: One of the six tickets already confirmed to carry a safety signal
  (§5.2 of `docs/ticket-handling-rules.md`), used as the fixed answer key the summary checks
  outcomes against.
- **Heated-Language Ticket**: `LIS-TKT-0041`, the confirmed counter-example — strong language, no
  real safety signal — used to confirm the system doesn't over-trigger on tone alone.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After a run, a saved report file exists containing one row for every one of the 60
  tickets that completed, with no ticket's row missing any of its four values (ID, decision,
  reason, expected-outcome label).
- **SC-002**: All six of the known safety tickets show a safety hand-off decision in the report,
  and `LIS-TKT-0041` does not.
- **SC-003**: A reader can state, from the report's closing summary alone, exactly how many of the
  six known safety tickets were caught and name every one that was missed, with zero additional
  lookups.

## Assumptions

- This feature runs the ticket-handling agents already built in `002-ticket-handling-agents`
  end to end (real model calls); it does not add a new deterministic simulation path, and it does
  not change how any agent or tool decides anything.
- "Reason" for a ticket's decision is whatever rationale the responsible tool or agent step
  already records for that decision (for example, a rejection reason, the safety signals found,
  or an escalation reason) — this feature surfaces that existing reasoning, it does not invent a
  new explanation of its own.
- The six safety-ticket IDs and the `LIS-TKT-0041` counter-example supplied for this feature match
  `docs/ticket-handling-rules.md` §5.2 and §12's existing answer key; this feature treats them as
  given, fixed facts to check against, not something it derives itself.
- Running the report again overwrites the previous report with the newer run's results, rather
  than keeping every past run — a single current report is what "the results report" in the
  request refers to.
