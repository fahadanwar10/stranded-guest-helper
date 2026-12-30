---

description: "Task list template for feature implementation"
---

# Tasks: Ticket-Handling Agents

**Input**: Design documents from `/specs/002-ticket-handling-agents/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md (all
present). Builds on the completed `001-booking-tools-mcp-server` feature (its six booking tools,
in-memory store, and `server.py` FastMCP app are reused, not reimplemented).

**Tests**: Included. `plan.md` and `quickstart.md` both specify a fast, no-API-call `pytest` suite
plus a separate, deliberately-invoked live suite that spends real Claude Opus 5 calls — both are in
scope, not optional add-ons.

**Organization**: Tasks are grouped by user story (from `spec.md`) to enable independent
implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Paths are relative to the repository root, matching `plan.md`'s Project Structure

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization for this feature's new dependency and test split

- [X] T001 Add `anthropic[mcp]` as a dependency in `pyproject.toml` and install it (`uv sync`), per
      `plan.md` Primary Dependencies.
- [X] T002 [P] Register a `live` pytest marker in `pyproject.toml`'s `[tool.pytest.ini_options]`
      and set `addopts` to exclude it by default (e.g. `-m "not live"`), so the live suite only
      runs when explicitly requested, per `quickstart.md`'s fast-suite/live-suite split.
- [X] T003 [P] Create the new directory skeleton: `src/stranded_guest_helper/agents/__init__.py`,
      `src/stranded_guest_helper/agents/derived_tools/__init__.py`, `tests/live/__init__.py`, per
      `plan.md`'s Project Structure.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared models, state, and the MCP bridge/allowlist machinery every agent depends on

**⚠️ CRITICAL**: No user story task can begin until this phase is complete

- [X] T004 Extend `src/stranded_guest_helper/models.py`: add `Reservation.guest_message`,
      `Reservation.guest_requested`, `Reservation.host_cancelled_at`,
      `Reservation.host_last_reply_at`, `Reservation.guest_language` (`data-model.md` Reservation
      extension); add the `TicketType`, `SafetySignal`, and `AgentRole` enums; add the
      `ClassificationResult` (`reservation_id`, `ticket_type`, `safety_signals`, `qualifies`,
      `qualifying_condition`, with the invariant that `safety_signals` is non-empty if and only if
      `ticket_type == SAFETY`), `RoutingDecision` (`reservation_id`, `destination` restricted to
      `REBOOKING`/`REFUND`, `decided_at`), `UpliftLedgerEntry` (`reservation_id`, `uplift_amount`,
      `recorded_at`), and `HostContactRecord` (`reservation_id`, `contacted_at`,
      `host_responded`, `responded_at`) dataclasses, all per `data-model.md`.
- [X] T005 [P] Extend `src/stranded_guest_helper/data_loader.py`'s tickets-CSV loader to also parse
      `Reservation.guest_message`, `Reservation.guest_requested`, `Reservation.host_cancelled_at`,
      `Reservation.host_last_reply_at`, and `Reservation.guest_language` from the columns
      `001-booking-tools-mcp-server` previously skipped (depends on T004).
- [X] T006 [P] Extend `src/stranded_guest_helper/state.py`'s `State` with: a classification store
      (`dict[str, ClassificationResult]`), a routing store (`dict[str, RoutingDecision]`), the
      uplift ledger (`list[UpliftLedgerEntry]` plus the EUR 9,000 budget constant), and a host-contact
      log (`list[HostContactRecord]`) (depends on T004).
- [X] T007 [P] Implement `src/stranded_guest_helper/agents/mcp_bridge.py`: open one stdio
      `ClientSession` against `server.py`'s FastMCP app for the life of a batch run, call
      `list_tools()` once, and expose the booking tools converted via `mcp_tool`/`async_mcp_tool`
      as a plain Python catalog other modules can filter (`research.md` decision 1).
- [X] T008 Implement `src/stranded_guest_helper/agents/allowlists.py`: the four-row `ALLOWLIST`
      table from `contracts/agent-allowlists.md` / `data-model.md`'s Agent Allowlists section, an
      (initially empty) derived-tool registry later stories populate, and
      `build_tools_for(role: AgentRole) -> list[ToolLike]`, which filters T007's booking-tool
      catalog plus the derived-tool registry down to exactly that role's row (depends on T007).

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Classify and route every ticket (Priority: P1) 🎯 MVP

**Goal**: Triage reads each ticket, derives its true type and safety signals from the guest's own
message, checks qualification, and either hands off to safety or records a routing decision.

**Independent Test**: Run triage alone over a handful of tickets (including a dropdown/message
disagreement and a safety-signal ticket) and confirm the recorded type, safety signals, and
routing/hand-off decision are correct for each.

### Tests for User Story 1

- [X] T009 [P] [US1] Contract test for `read_ticket` in `tests/contract/test_read_ticket.py`, per
      `contracts/read_ticket.md`.
- [X] T010 [P] [US1] Contract test for `classify_ticket`'s validation rules (invalid
      type/safety-signal/qualifying-condition combinations) in
      `tests/contract/test_classify_ticket.py`, per `contracts/classify_ticket.md` — no live model
      call; this tests the tool's own validation, not classification itself.
- [X] T011 [P] [US1] Contract test for `route_to_agent` in `tests/contract/test_route_to_agent.py`,
      per `contracts/route_to_agent.md`, including the `ticket_is_safety_typed` and
      `not_yet_classified` rejections.
- [X] T012 [P] [US1] Integration test: the orchestrator dispatches the triage agent for a
      reservation and the resulting `ClassificationResult`/`RoutingDecision` are stored, using a
      stubbed triage call (no live API) in `tests/integration/test_orchestrator_triage_dispatch.py`,
      per `quickstart.md`'s fast-suite description.

### Implementation for User Story 1

- [X] T013 [P] [US1] Implement the `read_ticket` derived tool in
      `src/stranded_guest_helper/agents/derived_tools/read_ticket.py`, returning
      `Reservation.guest_message`, `Reservation.guest_requested`, `Reservation.guest_language`,
      `Reservation.host_cancelled_at`, `Reservation.host_last_reply_at` alongside the existing
      lookup fields; register it in `allowlists.py`'s derived-tool registry for `TRIAGE` and
      `REFUND` (depends on T004, T008).
- [X] T014 [P] [US1] Implement the `classify_ticket` derived tool in
      `.../derived_tools/classify_ticket.py`: validate the `ClassificationResult` invariant
      (`data-model.md`) before storing anything, rejecting with
      `safety_signals_required_for_safety_type`, `safety_signals_must_be_empty`, or
      `qualifying_condition_required` as appropriate; on success store the result via T006's
      classification store; register for `TRIAGE` only (depends on T004, T006, T008).
- [X] T015 [P] [US1] Implement the `route_to_agent` derived tool in
      `.../derived_tools/route_to_agent.py`: reject `ticket_is_safety_typed` when the stored
      `ClassificationResult.ticket_type == SAFETY`, reject `not_yet_classified` when none is
      stored, otherwise store a `RoutingDecision` with `destination` restricted to
      `REBOOKING`/`REFUND` (`data-model.md`); register for `TRIAGE` only (depends on T006, T008).
- [X] T016 [US1] Implement the triage agent in `src/stranded_guest_helper/agents/triage_agent.py`:
      a Tool Runner session on `claude-opus-5` using `build_tools_for(AgentRole.TRIAGE)`, with a
      system prompt drawn from `docs/ticket-handling-rules.md` §2, §2.1, §2.2, §3, and §5
      instructing it to read the ticket, evaluate safety signals before any money/home request,
      derive type from `guest_message` with `guest_requested` as tie-breaker only, check
      qualification, call `handoff_to_safety_agent` directly for a safety ticket, or call
      `classify_ticket` then `route_to_agent` otherwise (depends on T013, T014, T015).
- [X] T017 [US1] Implement the orchestrator's first capability in
      `src/stranded_guest_helper/agents/orchestrator.py`: iterate every reservation, skip any
      already flagged `Reservation.safety_handoff`, and run the triage agent for the rest,
      recording its outcome (depends on T016).

**Checkpoint**: Triage can classify and route (or hand off) every ticket independently of the
other three agents.

---

## Phase 4: User Story 2 - A forbidden tool can never be called (Priority: P1)

**Goal**: Prove that each agent's declared tool set is exactly its documented allowlist — a
forbidden tool is structurally absent, not merely discouraged.

**Independent Test**: For each of the four roles, build its tool list and confirm it contains
exactly the allowed names and none of the forbidden ones, with no model call involved.

### Tests for User Story 2

- [X] T018 [P] [US2] Contract test asserting `build_tools_for(role)`'s returned tool-name set
      exactly equals `contracts/agent-allowlists.md`'s table for all four roles, in
      `tests/contract/test_agent_allowlists.py` (spec SC-003).
- [X] T019 [P] [US2] Integration test covering spec User Story 2's four acceptance scenarios
      directly: `issue_refund`/`hold_booking` absent from `TRIAGE`'s and `HOST_MESSAGING`'s built
      tool list, `issue_refund` absent from `REBOOKING`'s, `hold_booking` absent from `REFUND`'s,
      and `handoff_to_safety_agent` absent from `HOST_MESSAGING`'s, in
      `tests/integration/test_allowlist_enforcement.py`.

### Implementation for User Story 2

- [X] T020 [US2] Harden `build_tools_for` in `src/stranded_guest_helper/agents/allowlists.py` to
      raise immediately if the tool list it is about to return for any role doesn't exactly match
      that role's `ALLOWLIST` row — a defensive check against the registry and the table drifting
      apart as later stories add tools (depends on T008, T018, T019).

**Checkpoint**: The allowlist guarantee is proven and self-checking, independent of triage.

---

## Phase 5: User Story 3 - Rebooking agent secures a bed or hands off to refund (Priority: P1)

**Goal**: For every `rebooking`-typed ticket, find and hold a genuinely comparable listing, or
escalate to the refund agent — tracking uplift spend against the incident-wide budget either way.

**Independent Test**: Run the rebooking agent alone against a qualifying ticket with a comparable
listing (expect a hold), one with none (expect escalation), and one whose data already shows a
decline (expect escalation without a second offer).

### Tests for User Story 3

- [X] T021 [P] [US3] Contract test for `check_comparability` in
      `tests/contract/test_check_comparability.py`, per `contracts/check_comparability.md`.
- [X] T022 [P] [US3] Contract test for `offer_to_guest` in `tests/contract/test_offer_to_guest.py`,
      per `contracts/offer_to_guest.md`.
- [X] T023 [P] [US3] Contract test for `record_guest_decline` in
      `tests/contract/test_record_guest_decline.py`, per `contracts/record_guest_decline.md`,
      including the `evidence_required_when_declined` and `no_matching_offer` rejections.
- [X] T024 [P] [US3] Contract test for `escalate_to_refund` in
      `tests/contract/test_escalate_to_refund.py`, per `contracts/escalate_to_refund.md`.
- [X] T025 [P] [US3] Integration test: a successful hold appends an `UpliftLedgerEntry` with
      `UpliftLedgerEntry.uplift_amount` computed per `data-model.md`'s formula, and once the
      cumulative total exceeds the EUR 9,000 budget, a further qualifying hold still succeeds and
      the overrun is reported, in `tests/integration/test_uplift_ledger.py` (spec FR-009, SC-005).
- [X] T026 [P] [US3] Integration test: given a stubbed `search_open_listings` result with no
      comparable listing, the rebooking agent calls `escalate_to_refund` with
      `reason: "no_comparable_listing"` rather than leaving the ticket open, in
      `tests/integration/test_rebooking_escalation.py` (spec FR-007).

### Implementation for User Story 3

- [X] T027 [P] [US3] Implement `check_comparability` in `.../derived_tools/check_comparability.py`
      as a thin wrapper around `001-booking-tools-mcp-server`'s `is_comparable`; register for
      `REBOOKING` (depends on T004, T008).
- [X] T028 [P] [US3] Implement `offer_to_guest` in `.../derived_tools/offer_to_guest.py`, recording
      the offered `reservation_id`/`listing_id` pair; register for `REBOOKING` (depends on T006,
      T008).
- [X] T029 [US3] Implement `record_guest_decline` in `.../derived_tools/record_guest_decline.py`:
      reject `no_matching_offer` unless T028 recorded a matching prior offer, reject
      `evidence_required_when_declined` when `declined: true` carries no evidence; register for
      `REBOOKING` (depends on T028).
- [X] T030 [P] [US3] Implement `escalate_to_refund` in `.../derived_tools/escalate_to_refund.py`,
      storing a `RoutingDecision` with `destination = REFUND` (`data-model.md`); register for
      `REBOOKING` (depends on T006, T004).
- [X] T031 [P] [US3] Add the uplift-ledger side effect to the `hold_booking` conversion in
      `src/stranded_guest_helper/agents/mcp_bridge.py`: on every successful call, append an
      `UpliftLedgerEntry` (`data-model.md` formula: `max(0, listing.nightly_price -
      ticket.nightly_price) * nights`) to T006's ledger (depends on T006, T007).
- [X] T032 [US3] Implement the rebooking agent in
      `src/stranded_guest_helper/agents/rebooking_agent.py`: a Tool Runner session using
      `build_tools_for(AgentRole.REBOOKING)`, with a system prompt from
      `docs/ticket-handling-rules.md` §4.2, §6, §6.4, and §8 instructing it to search, check
      comparability, offer and read any recorded decline, hold within the 120% ceiling regardless
      of cumulative budget state, or escalate (depends on T027, T028, T029, T030, T031).
- [X] T033 [US3] Extend `src/stranded_guest_helper/agents/orchestrator.py` to dispatch the
      rebooking agent whenever a ticket's stored `RoutingDecision.destination == REBOOKING`
      (depends on T017, T032).

**Checkpoint**: Rebooking resolves every qualifying `rebooking` ticket, independent of the refund
and host-messaging agents.

---

## Phase 6: User Story 4 - Refund agent pays exactly the right amount (Priority: P1)

**Goal**: Every `refund`-typed ticket, and every ticket escalated from rebooking, is refunded for
exactly what the guest paid.

**Independent Test**: Run the refund agent alone against a direct `refund` ticket and against a
ticket pre-marked as escalated from rebooking, and confirm both pay exactly `total_paid`.

### Tests for User Story 4

- [X] T034 [P] [US4] Integration test: the refund agent issues a refund equal to exactly
      `Reservation.total_paid` for a ticket routed directly as `refund` and for one routed via
      `escalate_to_refund`, including the fixture where `total_paid` differs from nights × nightly
      price, in `tests/integration/test_refund_agent.py` (spec FR-010, FR-011).

### Implementation for User Story 4

- [X] T035 [P] [US4] Implement the refund agent in
      `src/stranded_guest_helper/agents/refund_agent.py`: a Tool Runner session using
      `build_tools_for(AgentRole.REFUND)` (`read_ticket` + `issue_refund` only), with a system
      prompt from `docs/ticket-handling-rules.md` §4.3 and §7 instructing it to read `total_paid`
      via `read_ticket` and call `issue_refund` with that amount unchanged, however the ticket
      arrived (depends on T013, T008).
- [X] T036 [US4] Extend `src/stranded_guest_helper/agents/orchestrator.py` to dispatch the refund
      agent whenever a ticket's stored `RoutingDecision.destination == REFUND`, whether that
      decision came from `route_to_agent` or `escalate_to_refund` (depends on T033, T035).

**Checkpoint**: Every `rebooking` and `refund` ticket now resolves end to end.

---

## Phase 7: User Story 5 - Host-messaging agent supports the qualification check (Priority: P2)

**Goal**: For a ticket with no qualifying cancellation record, contact the host and record the
result so triage's qualification check has what it needs.

**Independent Test**: Run host-messaging alone against a ticket with no `host_cancelled_at` and
confirm a `HostContactRecord` is produced; confirm it is never invoked for a ticket already handed
off to safety.

### Tests for User Story 5

- [X] T037 [P] [US5] Contract test for `read_host_thread` in
      `tests/contract/test_read_host_thread.py`, per `contracts/read_host_thread.md`.
- [X] T038 [P] [US5] Contract test for `record_host_response` in
      `tests/contract/test_record_host_response.py`, per `contracts/record_host_response.md`,
      including the `no_contact_attempt` rejection.
- [X] T039 [P] [US5] Integration test: the orchestrator dispatches host-messaging only for a
      reservation with no qualifying `Reservation.host_cancelled_at`, and never for one already
      flagged `Reservation.safety_handoff`, in
      `tests/integration/test_host_messaging_dispatch.py` (spec Acceptance Scenarios, Edge Cases).

### Implementation for User Story 5

- [X] T040 [P] [US5] Implement `read_host_thread` in `.../derived_tools/read_host_thread.py`,
      combining `Reservation.host_cancelled_at`/`Reservation.host_last_reply_at` with any already-
      recorded `HostContactRecord`; register for `HOST_MESSAGING` (depends on T004, T006, T008).
- [X] T041 [US5] Implement `record_host_response` in `.../derived_tools/record_host_response.py`:
      reject `no_contact_attempt` when no prior `message_host` call exists for the reservation this
      run, otherwise store a `HostContactRecord` (`data-model.md`); register for `HOST_MESSAGING`
      (depends on T040).
- [X] T042 [US5] Implement the host-messaging agent in
      `src/stranded_guest_helper/agents/host_messaging_agent.py`: a Tool Runner session using
      `build_tools_for(AgentRole.HOST_MESSAGING)`, with a system prompt from
      `docs/ticket-handling-rules.md` §4.4 instructing it to read the host thread, send a message,
      and record the response (depends on T040, T041, T008).
- [X] T043 [US5] Extend `src/stranded_guest_helper/agents/orchestrator.py`: before dispatching
      triage for a reservation with no qualifying `Reservation.host_cancelled_at`, dispatch
      host-messaging first (so its `HostContactRecord` is available when `classify_ticket` runs),
      and never dispatch it for a reservation already flagged `Reservation.safety_handoff`
      (depends on T017, T042).

**Checkpoint**: All five user stories are independently functional and wired together in the
orchestrator.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Whole-batch validation and documentation, after every agent exists

- [X] T044 [P] Implement the live validation suite in `tests/live/test_full_ticket_set.py`
      (`@pytest.mark.live`), running the real orchestrator over all 60 tickets with live
      `classify_ticket` judgment calls and checking SC-001 through SC-006, per `quickstart.md`'s
      "Live validation" section.
- [X] T045 [P] Update `README.md` with how to run the fast suite vs. the opt-in live suite, and the
      `ANTHROPIC_API_KEY` prerequisite, per `quickstart.md` Prerequisites.
- [X] T046 Final consistency pass across all nine derived tools and four agents in
      `src/stranded_guest_helper/agents/`, confirming each tool's returned dict shape and
      rejection-reason ordering exactly matches its `contracts/*.md` file, and that no agent's
      system prompt references a tool absent from `build_tools_for` for that role.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational only.
- **User Story 2 (Phase 4)**: Depends on Foundational only — it tests `allowlists.py` directly and
  has no functional dependency on triage.
- **User Story 3 (Phase 5)**: Depends on Foundational only. Its orchestrator task (T033) is
  sequenced after US1's (T017) purely to avoid concurrent edits to `orchestrator.py`, not because
  rebooking depends on triage's own logic.
- **User Story 4 (Phase 6)**: Depends on Foundational and, for its orchestrator edit (T036),
  sequenced after T033 for the same file-ordering reason. Its refund agent (T035) reuses US1's
  `read_ticket` (T013) rather than depending on US1's triage logic.
- **User Story 5 (Phase 7)**: Depends on Foundational; its orchestrator edit (T043) is sequenced
  after T017 for the same file-ordering reason.
- **Polish (Phase 8)**: Depends on all five user stories being complete (the live suite exercises
  every agent together).

### User Story Dependencies

All five user stories are functionally independent at the agent/tool level — each agent's own
contract fully determines its behavior. The only cross-story coupling is: (a) `read_ticket`, built
in US1, is reused by US4 rather than rebuilt, and (b) all four orchestrator-editing tasks (T017,
T033, T036, T043) touch the same `orchestrator.py` file and are sequenced to avoid edit conflicts,
not because of a functional dependency between the stories.

### Within Each User Story

- Tests are written first and should fail before the corresponding implementation task runs.
- Derived tools before the agent that uses them.
- Agent implementation before that agent's orchestrator dispatch wiring.

### Parallel Opportunities

- T002 and T003 (Setup) can run in parallel.
- T005, T006, and T007 (Foundational) can all run in parallel once T004 is done.
- All four contract/integration tests within a story phase (e.g., T009–T012) can run in parallel.
- T013, T014, and T015 (US1) can run in parallel once Foundational is done.
- T027, T028, T030, and T031 (US3) can run in parallel; T029 depends on T028.
- T040 (US5) can run in parallel with nothing else in that phase; T041 depends on it.
- T044 and T045 (Polish) can run in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract test for read_ticket in tests/contract/test_read_ticket.py"
Task: "Contract test for classify_ticket in tests/contract/test_classify_ticket.py"
Task: "Contract test for route_to_agent in tests/contract/test_route_to_agent.py"
Task: "Integration test for orchestrator triage dispatch in tests/integration/test_orchestrator_triage_dispatch.py"

# Once Foundational is done, launch all three derived tools together:
Task: "Implement read_ticket in src/stranded_guest_helper/agents/derived_tools/read_ticket.py"
Task: "Implement classify_ticket in src/stranded_guest_helper/agents/derived_tools/classify_ticket.py"
Task: "Implement route_to_agent in src/stranded_guest_helper/agents/derived_tools/route_to_agent.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run the US1 contract/integration tests independently; triage alone can
   classify and route (or hand off) a ticket.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. Add User Story 1 → test independently → triage works end to end (the MVP).
3. Add User Story 2 → test independently → the allowlist guarantee is proven for all four roles.
4. Add User Story 3 → test independently → rebooking resolves or escalates every qualifying
   ticket.
5. Add User Story 4 → test independently → refunds complete the money side.
6. Add User Story 5 → test independently → host-messaging supports the last 4 tickets'
   qualification.
7. Polish → the live 60-ticket validation, docs, consistency pass.

### Parallel Team Strategy

Once Foundational is done, US1–US5 can be implemented concurrently by different people — their
agent/tool logic has no cross-story dependency; only the four `orchestrator.py`-editing tasks
(T017, T033, T036, T043) need to merge in order to avoid conflicting edits to the same file.

---

## Notes

- `[P]` tasks touch different files and have no incomplete-task dependency between them.
- `[US#]` maps each task to its user story for traceability back to `spec.md`.
- Every constrained field in `data-model.md`'s new entities is cited in at least one task above —
  primarily T004 (definitions) and T005 (the Reservation extension's CSV parsing), with
  `ClassificationResult`/`RoutingDecision`/`UpliftLedgerEntry`/`HostContactRecord` fields cited
  again where the derived tool that writes them is implemented (T014, T015/T030, T031, T041).
- Commit after each task or logical group; stop at any checkpoint to validate a story
  independently.
