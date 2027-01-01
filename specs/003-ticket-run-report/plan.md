# Implementation Plan: Ticket Run Report

**Branch**: `003-ticket-run-report` | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Run all 60 tickets through the existing `002-ticket-handling-agents` pipeline and write a durable
Markdown report to `reports/ticket-run-report.md`, with one row per ticket (ID, decision, reason,
expected-outcome label) and a closing safety-catch summary. The model calls for this run go
through **OpenRouter** (`OPENROUTER_API_KEY` in `.env`), not a direct Anthropic API key — OpenRouter
is OpenAI-Chat-Completions-shaped, not Anthropic Messages-API-shaped, so the existing
`anthropic.beta.messages.tool_runner` harness cannot simply point at a different `base_url`; this
feature adds a second, OpenRouter-backed harness that drives the *same* underlying tool objects
002 already built, via the `openai` SDK and a hand-written tool-calling loop.

## Technical Context

**Language/Version**: Python 3.12 (same as `001`/`002`)

**Primary Dependencies**: `openai` (new — the documented way to call OpenRouter's
OpenAI-Chat-Completions-compatible API, `base_url="https://openrouter.ai/api/v1"`); reuses
`002-ticket-handling-agents`'s existing `allowlists.build_tools_for(role, booking_tools)` output
directly — each returned tool object already exposes `.name`, `.description`, `.input_schema`,
and `.func` (confirmed on both the `@beta_async_tool`-decorated derived tools and the
`async_mcp_tool`-converted booking tools), which is everything an OpenAI-shaped `tools=[...]`
entry and a manual dispatch loop need; no change to those tool objects themselves

**Storage**: None persistent beyond the report file itself (`reports/ticket-run-report.md`,
overwritten each run per spec FR-009) and one additive field on the existing `RoutingDecision`
dataclass (`reason: str | None`) so `escalate_to_refund`'s already-accepted `reason` argument is
actually kept somewhere, instead of being returned to the model and then discarded

**Testing**: `pytest` for the report-formatting logic (`build_report(state) -> str`), using a
hand-built `state` fixture with no API calls — the same fast/live split as `002`. The actual
batch-and-report run is a real, deliberate action (spends OpenRouter credits, takes several
minutes), invoked directly, not hidden inside the default test suite

**Target Platform**: Same local batch process as `002`, calling OpenRouter over HTTPS instead of
api.anthropic.com

**Project Type**: Single project, extending the existing `src/stranded_guest_helper/` package

**Performance Goals**: Not a stated requirement; one run processes 60 tickets through the same
agent sequence `002` already defined, now over OpenRouter instead of the Anthropic API directly

**Constraints**: The report MUST reflect whatever `state` holds even if the run is interrupted
partway (spec FR-008) — the report-writing step runs in a `finally` block around the batch run,
never only on a clean exit; the report file is always overwritten, never appended to (spec FR-009)

**Scale/Scope**: 60 tickets, 1 new dependency, 1 new module pair (an OpenRouter tool-calling
harness + a report builder), 1 additive data-model field, 0 changes to any existing agent's
decision logic

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unedited template — no ratified principles exist
for this project, as already noted in `001` and `002`'s plans. Not a blocker here either.
Re-checked after Phase 1 design: unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/003-ticket-run-report/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
src/
└── stranded_guest_helper/
    ├── models.py                      # extended: RoutingDecision gains `reason`
    ├── agents/
    │   ├── openrouter_runner.py        # new: generic OpenAI-shaped tool-calling loop
    │   │                                # against OpenRouter, driving the *same* tool
    │   │                                # objects allowlists.build_tools_for() already
    │   │                                # returns (reads .name/.description/.input_schema,
    │   │                                # calls .func())
    │   ├── triage_agent.py             # +run_triage_via_openrouter (reuses SYSTEM_PROMPT)
    │   ├── rebooking_agent.py          # +run_rebooking_via_openrouter (reuses SYSTEM_PROMPT)
    │   ├── refund_agent.py             # +run_refund_via_openrouter (reuses SYSTEM_PROMPT)
    │   ├── host_messaging_agent.py     # +run_host_messaging_via_openrouter (reuses SYSTEM_PROMPT)
    │   └── derived_tools/
    │       └── escalate_to_refund.py   # extended: stores its `reason` arg onto RoutingDecision
    └── report.py                       # new: build_report(state) -> str (pure, testable) and
                                         # run_batch_and_write_report(path) (runs the batch via
                                         # the OpenRouter runners, writes the report in `finally`)

reports/
└── ticket-run-report.md               # the saved, overwritten-each-run report (spec FR-003/009)

scripts/
└── run_ticket_report.py               # thin CLI entry point: load_state() + run_batch_and_write_report()

tests/
├── unit/
│   └── test_report_formatting.py      # build_report() against a hand-built state, no API calls
└── live/
    └── test_openrouter_full_run.py    # optional: wraps the same real run as a @pytest.mark.live
                                         # test, for consistency with 002's pattern
```

**Structure Decision**: Single project, extending the existing package exactly as `002` extended
`001`. Nothing in `001`'s or `002`'s own tool/agent decision logic changes; this feature adds one
new harness (`openrouter_runner.py`) that drives the same tool objects through a different
transport, one new pure-formatting module (`report.py`), one tiny additive data-model field, and
one script that actually produces the artifact the spec asks for. `reports/` and `scripts/` are
new top-level directories because neither an LLM-call harness nor a saved output artifact fit
inside `src/` or `tests/`.

## Complexity Tracking

*No constitution violations to justify — see Constitution Check above.*
