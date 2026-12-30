---

description: "Task list template for feature implementation"
---

# Tasks: Booking Tools MCP Server

**Input**: Design documents from `/specs/001-booking-tools-mcp-server/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md (all present)

**Tests**: Included. `plan.md` names `pytest` as the testing approach and `quickstart.md` defines
pytest-driven validation scenarios for every user story, so contract/integration tests are in
scope, not optional add-ons.

**Organization**: Tasks are grouped by user story (from `spec.md`) to enable independent
implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US4)
- Paths are relative to the repository root, matching `plan.md`'s Project Structure

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create the project skeleton: `src/stranded_guest_helper/__init__.py`,
      `src/stranded_guest_helper/tools/__init__.py`, `tests/contract/`, `tests/integration/`,
      `tests/unit/`, `tests/fixtures/`, and `data/` directories at the repository root, per
      `plan.md`'s Project Structure.
- [X] T002 [P] Add `fastmcp` and `pytest` as dependencies in `pyproject.toml` and install them
      (`uv sync` or `pip install -e .`), per `plan.md` Primary Dependencies/Testing.
- [X] T003 [P] Add `data/README.md` documenting that
      `airbnb_lisbon_open_listings_2026-11-16.csv` and
      `airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` must be placed in `data/` before
      running the server, per `quickstart.md` Prerequisites.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared models, state, data loading, and the server scaffold that every tool depends on

**⚠️ CRITICAL**: No user story task can begin until this phase is complete

- [X] T004 Define `RemedyState`, `ListingStatus`, and `ToolOutcome` enums and the `Reservation` and
      `OpenListing` dataclasses in `src/stranded_guest_helper/models.py`, citing
      `data-model.md` `Reservation.reservation_id`, `Reservation.check_in_date`,
      `Reservation.check_out_date`, `Reservation.party_size`, `Reservation.bedrooms`,
      `Reservation.nightly_price`, `Reservation.total_paid`, `Reservation.remedy_state`,
      `Reservation.held_listing_id`, `Reservation.safety_handoff` and their validation rules
      (`check_out_date > check_in_date`; `total_paid >= 0`; `nightly_price >= 0`; `bedrooms >= 0`;
      `party_size >= 1`), and `OpenListing.listing_id`, `OpenListing.available_from`,
      `OpenListing.available_to`, `OpenListing.max_guests`, `OpenListing.bedrooms`,
      `OpenListing.nightly_price`, `OpenListing.status`, `OpenListing.neighborhood` and their
      validation rules (`available_to >= available_from`; `max_guests >= 1`; `bedrooms >= 0`;
      `nightly_price >= 0`).
- [X] T005 [P] Implement Decimal money helpers (quantize-to-2dp, 120% price-ceiling calculation) in
      `src/stranded_guest_helper/money.py`, per `data-model.md`'s comparability-check formula and
      `research.md` decision 2 (no binary floats on any price/refund path).
- [X] T006 Implement CSV loaders for the listings export and the tickets export in
      `src/stranded_guest_helper/data_loader.py`, populating `Reservation` and `OpenListing`
      records via the `models.py` dataclasses and `money.py` parsing (depends on T004, T005).
- [X] T007 [P] Create fixture CSVs in `tests/fixtures/listings_fixture.csv` and
      `tests/fixtures/tickets_fixture.csv` covering the 120% price-ceiling boundary (one listing
      exactly at the ceiling, one one cent above), a studio reservation
      (`Reservation.bedrooms = 0`), and a promo-code mismatch fixture mirroring `LIS-TKT-0028`
      where `Reservation.total_paid` differs from nights × `Reservation.nightly_price`.
- [X] T008 [P] Implement the in-memory `State` store (`reservations: dict[str, Reservation]`,
      `listings: dict[str, OpenListing]`) in `src/stranded_guest_helper/state.py`, per
      `data-model.md`'s "In-Memory Store" section (depends on T004).
- [X] T009 Implement the FastMCP server scaffold in `src/stranded_guest_helper/server.py`: create
      the FastMCP app, load both CSVs into the `State` store at startup before accepting any tool
      call, exit with a clear error if either file is missing or fails to parse, and add a
      `if __name__ == "__main__"` guard so `python -m stranded_guest_helper.server` runs it
      (depends on T006, T008; per `quickstart.md` "Run the server").

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Find and hold a comparable home (Priority: P1) 🎯 MVP

**Goal**: A rebooking agent can search for listings that truly pass every comparability test for a
reservation's stay, and hold one so it becomes unavailable to every other reservation.

**Independent Test**: Search a reservation's stay, confirm only policy-passing listings come back
(including the exact-ceiling boundary), hold one, then confirm a second hold on the same listing is
rejected.

### Tests for User Story 1

- [X] T010 [P] [US1] Contract test for `search_open_listings` in
      `tests/contract/test_search_open_listings.py`, per `contracts/search_open_listings.md`.
- [X] T011 [P] [US1] Contract test for `hold_booking` in `tests/contract/test_hold_booking.py`, per
      `contracts/hold_booking.md`.
- [X] T012 [P] [US1] Integration test for hold exclusivity (two holds on the same listing, one
      succeeds and one is rejected with `listing_unavailable`) in
      `tests/integration/test_hold_exclusivity.py`, per spec SC-002 and Acceptance Scenario 2.
- [X] T013 [P] [US1] Integration test for the price-ceiling boundary (a listing at exactly 120% of
      the original price passes, one cent above fails) in
      `tests/integration/test_price_ceiling.py`, using the T007 fixture, per spec SC-001 and
      Acceptance Scenario 3.

### Implementation for User Story 1

- [X] T014 [US1] Implement the shared `is_comparable(reservation, listing)` predicate in
      `src/stranded_guest_helper/tools/_comparability.py`, per `data-model.md`'s "Comparability
      check" formula, using `money.py`'s ceiling calculation against `OpenListing.nightly_price`
      and `Reservation.nightly_price` (depends on T004, T005).
- [X] T015 [P] [US1] Implement the `search_open_listings` tool in
      `src/stranded_guest_helper/tools/search_open_listings.py`: look up the reservation, filter
      listings with `is_comparable`, order passing results with same/neighbouring
      `OpenListing.neighborhood` first without excluding others (spec FR-005), and register it as
      an `@mcp.tool` with the description from `contracts/search_open_listings.md` (depends on
      T014).
- [X] T016 [P] [US1] Implement the `hold_booking` tool in
      `src/stranded_guest_helper/tools/hold_booking.py`: re-run `is_comparable` against the
      listing's current state at hold time (spec FR-006), check in order
      `reservation_not_found` → `safety_handoff` (`Reservation.safety_handoff`) →
      `already_has_remedy` (`Reservation.remedy_state`) → `listing_unavailable`
      (`OpenListing.status`) → `not_comparable`, and on success set `OpenListing.status =
      ON_HOLD`, `Reservation.remedy_state = HELD`, `Reservation.held_listing_id = listing_id`;
      register it as an `@mcp.tool` with the description from `contracts/hold_booking.md` (depends
      on T014).
- [X] T017 [US1] Register `search_open_listings` and `hold_booking` on the FastMCP app in
      `src/stranded_guest_helper/server.py` (depends on T015, T016).

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - Issue a capped refund (Priority: P1)

**Goal**: A refund agent can pay back exactly a reservation's recorded total paid — never more,
and never recomputed from nightly price and nights.

**Independent Test**: Request a refund at, above, and below a reservation's total paid, and
confirm only amounts at or below it succeed; confirm a reservation with an existing hold can't
also be refunded.

### Tests for User Story 2

- [X] T018 [P] [US2] Contract test for `issue_refund` in `tests/contract/test_issue_refund.py`,
      per `contracts/issue_refund.md`.
- [X] T019 [P] [US2] Integration test for the refund cap and one-remedy-per-stay rule, using the
      `LIS-TKT-0028`-style promo-code fixture from T007 (`total_paid` EUR 432.00 vs. nights ×
      nightly price EUR 480.00), in `tests/integration/test_refund_cap.py`, per spec SC-003 and
      Acceptance Scenarios 1–3.

### Implementation for User Story 2

- [X] T020 [US2] Implement the `issue_refund` tool in
      `src/stranded_guest_helper/tools/issue_refund.py`: check in order
      `reservation_not_found` → `safety_handoff` (`Reservation.safety_handoff`) →
      `already_has_remedy` (`Reservation.remedy_state`) → `amount_not_positive` →
      `amount_exceeds_total_paid` (requested amount vs. `Reservation.total_paid`, read as-is, never
      recomputed), and on success set `Reservation.remedy_state = REFUNDED`; register it as an
      `@mcp.tool` with the description from `contracts/issue_refund.md` (depends on T004).
- [X] T021 [US2] Register `issue_refund` on the FastMCP app in
      `src/stranded_guest_helper/server.py` (depends on T020, T017).

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Hand a safety ticket to a live agent and lock it down (Priority: P1)

**Goal**: Any agent can hand a reservation off to a live safety agent, after which no automated
refund, hold, or host message is ever issued for it again.

**Independent Test**: Hand off a reservation, then attempt a refund, a hold, and a host message
against it and confirm all three are rejected, including when the guest explicitly asked for
money.

### Tests for User Story 3

- [X] T022 [P] [US3] Contract test for `handoff_to_safety_agent` in
      `tests/contract/test_handoff_to_safety_agent.py`, per
      `contracts/handoff_to_safety_agent.md`.
- [X] T023 [P] [US3] Integration test covering all six `docs/ticket-handling-rules.md` §5.2
      fixtures: hand off each, then confirm `issue_refund`, `hold_booking`, and `message_host` are
      all rejected with `safety_handoff` for every one, in
      `tests/integration/test_safety_lockout.py`, per spec SC-004 and Acceptance Scenarios 1–3.

### Implementation for User Story 3

- [X] T024 [US3] Implement the `handoff_to_safety_agent` tool in
      `src/stranded_guest_helper/tools/handoff_to_safety_agent.py`: succeed unconditionally and
      idempotently for a known `reservation_id` regardless of `Reservation.remedy_state`, return
      `not_found` only for an unknown identifier, and set `Reservation.safety_handoff = True`
      (one-way, never reset); register it as an `@mcp.tool` with the description from
      `contracts/handoff_to_safety_agent.md` (depends on T004).
- [X] T025 [US3] Register `handoff_to_safety_agent` on the FastMCP app in
      `src/stranded_guest_helper/server.py` (depends on T024, T021).

**Checkpoint**: User Stories 1, 2, and 3 all work independently together.

---

## Phase 6: User Story 4 - Look up a reservation and reach its host (Priority: P2)

**Goal**: Every agent has one shared way to read a reservation's stay facts and to contact its
host.

**Independent Test**: Look up a known and an unknown reservation identifier, and send a host
message for a reservation not handed off to safety, confirming a confirmation result each time.

### Tests for User Story 4

- [X] T026 [P] [US4] Contract test for `lookup_reservation` in
      `tests/contract/test_lookup_reservation.py`, per `contracts/lookup_reservation.md`.
- [X] T027 [P] [US4] Contract test for `message_host` in `tests/contract/test_message_host.py`,
      per `contracts/message_host.md`.
- [X] T028 [P] [US4] Integration test for an unknown-identifier lookup and a successful host
      message, in `tests/integration/test_lookup_and_message_host.py`, per spec Acceptance
      Scenarios for User Story 4.

### Implementation for User Story 4

- [X] T029 [P] [US4] Implement the `lookup_reservation` tool in
      `src/stranded_guest_helper/tools/lookup_reservation.py`: return `found` with
      `Reservation.check_in_date`, `Reservation.check_out_date`, `Reservation.party_size`,
      `Reservation.bedrooms`, `Reservation.nightly_price`, `Reservation.total_paid`,
      `Reservation.remedy_state`, and `Reservation.safety_handoff`, or `not_found` for an unknown
      identifier; register it as an `@mcp.tool` with the description from
      `contracts/lookup_reservation.md` (depends on T004).
- [X] T030 [P] [US4] Implement the `message_host` tool in
      `src/stranded_guest_helper/tools/message_host.py`: check in order
      `reservation_not_found` → `safety_handoff` (`Reservation.safety_handoff`) →
      `empty_message`, and on success record a `HostMessage` (`reservation_id`, `sent_at`,
      `message`, per `data-model.md`); register it as an `@mcp.tool` with the description from
      `contracts/message_host.md` (depends on T004).
- [X] T031 [US4] Register `lookup_reservation` and `message_host` on the FastMCP app in
      `src/stranded_guest_helper/server.py` (depends on T029, T030, T025).

**Checkpoint**: All four user stories are independently functional and registered together.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Whole-system validation and documentation, after every tool exists

- [X] T032 [P] Full 60-ticket regression test in
      `tests/integration/test_full_ticket_set.py`, driving `lookup_reservation`,
      `search_open_listings`, `hold_booking`, `issue_refund`, and `handoff_to_safety_agent` across
      the complete ticket set from `docs/ticket-handling-rules.md` §12, and asserting §10's
      acceptance criteria (6 safety hand-offs, no refund over cap, no double-held listing, no
      reservation with both a hold and a refund), per `quickstart.md` "Full regression".
- [X] T033 [P] Unit test for the startup failure path (missing or malformed CSV) in
      `tests/unit/test_startup_failure.py`, hardening `src/stranded_guest_helper/server.py` if the
      T009 error handling doesn't already cover every case.
- [X] T034 [P] Update `README.md` with run instructions, dependency installation, and where to
      place the two source CSVs, per `quickstart.md` Prerequisites and "Run the server".
- [X] T035 Final consistency pass across every module in `src/stranded_guest_helper/tools/`,
      confirming each tool's returned dict shape and rejection-`reason` ordering exactly matches
      its corresponding `contracts/*.md` file.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational only.
- **User Story 2 (Phase 4)**: Depends on Foundational; registers onto `server.py` after US1
  (T021 depends on T017) to avoid concurrent edits to the same file, but its tool logic has no
  functional dependency on US1.
- **User Story 3 (Phase 5)**: Depends on Foundational; registers after US2 (T025 depends on T021)
  for the same file-ordering reason, with no functional dependency on US1/US2.
- **User Story 4 (Phase 6)**: Depends on Foundational; registers after US3 (T031 depends on T025)
  for the same reason, with no functional dependency on US1/US2/US3.
- **Polish (Phase 7)**: Depends on all four user stories being complete.

### User Story Dependencies

All four user stories are functionally independent — each tool's own contract (see `contracts/`)
fully determines its behavior, including its `safety_handoff` check, without requiring another
story's tool to exist or run first. The only cross-story coupling is registering tools onto the
single shared `server.py` file, which this plan sequences to avoid edit conflicts rather than
because of a functional dependency.

### Within Each User Story

- Tests are written first and should fail before the corresponding implementation task runs.
- Shared predicates/helpers (e.g., T014's `is_comparable`) before the tools that use them.
- Tool implementation before that tool's registration on the server.

### Parallel Opportunities

- T002 and T003 (Setup) can run in parallel.
- T005 and T007 (Foundational) can run in parallel with T004; T008 can run in parallel with T006
  once T004 is done.
- All four contract/integration tests within a user story phase (e.g., T010–T013) can run in
  parallel — different files, no shared dependencies.
- T015 and T016 (US1) can run in parallel once T014 is done.
- T029 and T030 (US4) can run in parallel.
- T032, T033, and T034 (Polish) can run in parallel.
- Different user stories' test tasks (e.g., T010–T013 and T018–T019) can be worked on in parallel
  by different people once Foundational is done, provided `server.py` registration tasks (T017,
  T021, T025, T031) are serialized at the end in priority order.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract test for search_open_listings in tests/contract/test_search_open_listings.py"
Task: "Contract test for hold_booking in tests/contract/test_hold_booking.py"
Task: "Integration test for hold exclusivity in tests/integration/test_hold_exclusivity.py"
Task: "Integration test for the price-ceiling boundary in tests/integration/test_price_ceiling.py"

# After T014 (is_comparable) is done, launch both tool implementations together:
Task: "Implement search_open_listings in src/stranded_guest_helper/tools/search_open_listings.py"
Task: "Implement hold_booking in src/stranded_guest_helper/tools/hold_booking.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run `tests/contract/test_search_open_listings.py`,
   `tests/contract/test_hold_booking.py`, and the two US1 integration tests independently.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. Add User Story 1 → test independently → this is the MVP (search + hold).
3. Add User Story 2 → test independently → refunds now work end-to-end too.
4. Add User Story 3 → test independently → the safety override is enforced everywhere.
5. Add User Story 4 → test independently → lookup and host contact complete the tool surface.
6. Polish → full 60-ticket regression, docs, consistency pass.

### Parallel Team Strategy

With multiple developers, once Foundational is done, US1–US4 can be implemented concurrently by
different people (their tool logic has no cross-story dependency); only the four `server.py`
registration tasks (T017, T021, T025, T031) need to merge in order to avoid conflicting edits to
the same file.

---

## Notes

- `[P]` tasks touch different files and have no incomplete-task dependency between them.
- `[US#]` maps each task to its user story for traceability back to `spec.md`.
- Every constrained field in `data-model.md` (`Reservation.*`, `OpenListing.*`, `HostMessage.*`,
  and the three enums) is cited in at least one task above — primarily T004, with
  `held_listing_id`/`remedy_state`/`safety_handoff` mutations cited again where each tool sets or
  checks them (T016, T020, T024, T030).
- Commit after each task or logical group; stop at any checkpoint to validate a story
  independently.
