# Implementation Plan: Ticket-Handling Agents

**Branch**: `002-ticket-handling-agents` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Build four Claude-powered agents (triage, rebooking, refund, host-messaging) as Python batch
processes, each a distinct `anthropic` SDK Tool Runner session over `claude-opus-5`. Each agent's
tool surface is a fixed Python list built once from two sources: the subset of the existing
`001-booking-tools-mcp-server` MCP tools its `docs/ticket-handling-rules.md` §4 allowlist permits
(converted from the running FastMCP server via the SDK's local MCP-to-tool-runner helpers, never
the hosted MCP connector, since the server is a local stdio process for a batch job, not a public
URL), plus its own new derived tools (`read_ticket`, `classify_ticket`, `route_to_agent`,
`check_comparability`, `offer_to_guest`, `record_guest_decline`, `escalate_to_refund`,
`read_host_thread`, `record_host_response`) implemented as plain `@beta_tool` Python functions. A
tool outside an agent's list is never declared to that agent's request, so it is structurally
uncallable, not merely discouraged. A deterministic Python orchestrator — not an LLM — reads each
triage decision and dispatches the next agent, runs the whole 60-ticket batch, and tracks the
uplift ledger and completion report across the run.

## Technical Context

**Language/Version**: Python 3.12 (same as `001-booking-tools-mcp-server`)

**Primary Dependencies**: `anthropic` SDK with the `mcp` extra (`anthropic[mcp]`) for the beta Tool
Runner (`client.beta.messages.tool_runner`) and its local MCP conversion helpers
(`anthropic.lib.tools.mcp.mcp_tool` / `async_mcp_tool`); the `mcp` client package (already present
transitively via `fastmcp`) to open a stdio session against the existing FastMCP server; the six
booking tools and their in-memory store from `001-booking-tools-mcp-server`, imported and run
in-process (no change to that feature's own contracts)

**Storage**: None persistent, extending `001-booking-tools-mcp-server`'s in-memory approach. The
tickets' classification/qualification fields (`guest_message`, `guest_requested`,
`host_cancelled_at`, `host_last_reply_at`, `guest_language`, `opened_at`) are loaded into the same
in-memory reservation store at batch start. New in-memory state for this feature: the uplift
ledger, host-contact records, and each ticket's classification/routing result, all scoped to one
batch run

**Testing**: `pytest`, split the same way `001-booking-tools-mcp-server`'s regression was split —
fast, deterministic, no-API-call tests for everything that doesn't require live model judgment
(each agent's tool-list construction, the derived tools' own logic, the orchestrator's routing and
ledger bookkeeping, using scripted/stubbed classification results), plus a separately-invoked live
batch validation script that spends real Claude Opus 5 calls across the 60-ticket set to check
SC-001/SC-002/SC-004-006 (not run by default `pytest`, since it costs money and its classification
step is non-deterministic by design)

**Target Platform**: A local batch CLI process: spawns/connects to the existing FastMCP server
over stdio, makes Claude API calls per ticket per agent, run on Linux or macOS

**Project Type**: Single project, extending the existing `src/stranded_guest_helper/` package with
a new `agents/` subpackage

**Performance Goals**: Not a stated requirement; one batch run processes 60 tickets, each needing
one triage call plus one downstream agent call (and, for 4 tickets, a host-messaging call) — a few
hundred Claude API calls total per full run, dominated by model latency, not local computation

**Constraints**: Every agent's declared tool list MUST be computable and verifiable without calling
the model (FR-001/SC-003 must be testable structurally); money and comparability logic already
enforced by `001-booking-tools-mcp-server`'s tools MUST NOT be re-implemented or loosened by any
agent or derived tool; a ticket recorded as handed off to safety MUST become unreachable to the
other three agents at the orchestrator level, not only inside each agent's own prompt

**Scale/Scope**: 4 agents, 9 new derived tools, 1 batch orchestrator, 60 tickets, reusing the 6
existing booking tools and 450-listing store from `001-booking-tools-mcp-server`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unedited template (all principle sections are
placeholders) — no ratified principles exist for this project. As with
`001-booking-tools-mcp-server`, this check has nothing to evaluate and is not a blocker.
Re-checked after Phase 1 design: still no ratified principles; still not a blocker.

## Project Structure

### Documentation (this feature)

```text
specs/002-ticket-handling-agents/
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
    ├── __init__.py
    ├── server.py                    # unchanged: 001's FastMCP app + the six booking tools
    ├── models.py                    # extended: Reservation gains classification/qualification
    │                                 fields; new ClassificationResult, RoutingDecision,
    │                                 UpliftLedgerEntry, HostContactRecord
    ├── money.py                      # unchanged
    ├── data_loader.py                # extended: also parses guest_message, guest_requested,
    │                                 host_cancelled_at, host_last_reply_at, guest_language,
    │                                 opened_at from the tickets CSV
    ├── state.py                      # extended: adds the uplift ledger and host-contact log
    ├── tools/                        # unchanged: the six booking tools from 001
    └── agents/
        ├── __init__.py
        ├── mcp_bridge.py             # opens one stdio MCP session against server.py;
        │                             lists its tools once per batch run
        ├── allowlists.py             # the four §4 allowlists as plain Python data, and the
        │                             function that builds each agent's filtered `tools=[...]`
        ├── derived_tools/
        │   ├── __init__.py
        │   ├── read_ticket.py
        │   ├── classify_ticket.py     # LLM-driven: the only derived tool that itself makes
        │   │                          a model judgment call rather than reading/writing state
        │   ├── route_to_agent.py
        │   ├── check_comparability.py
        │   ├── offer_to_guest.py
        │   ├── record_guest_decline.py
        │   ├── escalate_to_refund.py
        │   ├── read_host_thread.py
        │   └── record_host_response.py
        ├── triage_agent.py
        ├── rebooking_agent.py
        ├── refund_agent.py
        ├── host_messaging_agent.py
        └── orchestrator.py           # the deterministic batch runner: reads each ticket,
                                       # runs triage, dispatches the routed agent, enforces the
                                       # safety-handoff lockout at the routing level, produces
                                       # the per-ticket completion report

tests/
├── contract/      # one module per derived tool + one per agent's allowlist construction
├── integration/   # orchestrator routing/lockout/ledger tests, using stubbed classification
│                   # results (no live API calls)
├── unit/           # per-tool logic (e.g. check_comparability wraps 001's is_comparable)
└── live/           # the opt-in, real-API 60-ticket batch validation (never run by default
                    # `pytest`; see quickstart.md)
```

**Structure Decision**: Single project, extending `001-booking-tools-mcp-server`'s existing
package rather than creating a second one — these four agents are consumers of that feature's six
tools and in-memory store, not a separate service. The new `agents/` subpackage keeps the
LLM-facing code (agents, derived tools, the MCP bridge) separate from the deterministic booking
tools it calls, and `tests/live/` isolates the only tests in this feature that cost money and are
not deterministic, matching how `001-booking-tools-mcp-server`'s full-dataset regression was kept
separate from its fixture-based tests.

## Complexity Tracking

*No constitution violations to justify — see Constitution Check above.*
