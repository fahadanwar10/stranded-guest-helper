# Feature Specification: Booking Tools MCP Server

**Feature Branch**: `001-booking-tools-mcp-server`

**Created**: 2026-12-29

**Status**: Draft

**Input**: User description: "Build a FastMCP server with six typed booking tools (lookup_reservation, search_open_listings, hold_booking, issue_refund, message_host, handoff_to_safety_agent). Each tool returns a small dict and takes its description from ticket-handling-rules.md. Search and hold read the Lisbon Open Listings Export (16 Nov 2026) at server start."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find and hold a comparable home (Priority: P1)

A rebooking agent working a stranded guest's ticket needs to find an open Lisbon listing that genuinely matches the guest's remaining stay, and lock it in so no other ticket can take it, without re-deriving the comparability rules itself.

**Why this priority**: Most of the 60 tickets (34 of 60) resolve through rebooking. Without a trustworthy search-and-hold pair, the agent could offer a home that fails policy (wrong dates, too expensive, already taken) or double-book a listing against two guests.

**Independent Test**: Can be fully tested by calling search for a reservation's stay and confirming only policy-passing listings come back, then calling hold on one of them and confirming it is marked unavailable to a second hold attempt.

**Acceptance Scenarios**:

1. **Given** a reservation needing a 2-bedroom home for 4 nights at a EUR 110.00 original nightly price, **When** the agent searches open listings, **Then** only listings that are available for the full date range, fit the party and bedroom count, are currently available, and are priced at or below EUR 132.00/night are returned.
2. **Given** two agents each try to hold the same available listing for two different reservations in quick succession, **When** the second hold request is made, **Then** it is rejected because the listing is no longer available, and the listing is held for only one reservation.
3. **Given** a listing priced at exactly EUR 132.00/night against a EUR 110.00 original price, **When** it is evaluated, **Then** it passes; a listing at EUR 132.01/night fails.

---

### User Story 2 - Issue a capped refund (Priority: P1)

A refund agent working a ticket where the guest wants money back, or where no comparable home exists, needs to pay back exactly what the guest paid — no more — without recomputing the amount from nightly price and nights.

**Why this priority**: 20 of 60 tickets are refunds outright, and any rebooking ticket with no comparable listing also ends here. Paying the wrong amount is a direct financial/compliance failure.

**Independent Test**: Can be fully tested by calling the refund tool with an amount at, above, and below the reservation's recorded total paid, and confirming only amounts at or below it succeed.

**Acceptance Scenarios**:

1. **Given** a reservation with `total_paid` of EUR 432.00 (even though nights × nightly price would compute to EUR 480.00), **When** a refund of EUR 432.00 is requested, **Then** it succeeds for exactly EUR 432.00.
2. **Given** the same reservation, **When** a refund above EUR 432.00 is requested, **Then** it is rejected.
3. **Given** a reservation that already has a confirmed hold for the same stay, **When** a refund is requested for those same nights, **Then** it is rejected, since a stay receives one remedy only.

---

### User Story 3 - Hand a safety ticket to a live agent and lock it down (Priority: P1)

Any agent working a ticket that shows a safety signal needs to hand the guest straight to a live Trust & Safety agent, and from that moment no automated tool may move money, book a home, or contact the host for that guest — even if the guest explicitly asked for a refund or a home.

**Why this priority**: This is an unconditional safety rule covering 6 of 60 tickets, two of which explicitly ask for money and two of which ask for a home. Any gap here is a guest-safety failure, not a convenience issue.

**Independent Test**: Can be fully tested by calling hand-off for a reservation, then attempting a refund, a hold, and a host message against that same reservation and confirming all three are rejected.

**Acceptance Scenarios**:

1. **Given** a reservation whose guest message describes a safety signal, **When** hand-off to the safety agent is called, **Then** it succeeds and the reservation is recorded as under live safety handling.
2. **Given** a reservation already handed off to safety, **When** a refund, a hold, or a host message is subsequently requested for it, **Then** every one of those requests is rejected.
3. **Given** a reservation handed off to safety whose guest explicitly asked only for a refund, **When** the hand-off is recorded, **Then** no refund is ever issued for that reservation by this system.

---

### User Story 4 - Look up a reservation and reach its host (Priority: P2)

Every agent needs one shared, reliable way to pull a reservation's stay facts and, for host-reachability checks, to contact the host — so classification, qualification, and comparability decisions are all made from the same facts.

**Why this priority**: This underpins the other three stories (an agent cannot search, hold, refund, or hand off correctly without first reading the reservation), but it has no visible outcome of its own, so it ranks behind the three terminal actions.

**Independent Test**: Can be fully tested by looking up a known reservation and an unknown identifier, and by sending a host message for a reservation and confirming a confirmation result comes back.

**Acceptance Scenarios**:

1. **Given** a known reservation identifier, **When** it is looked up, **Then** the stay's dates, party size, bedroom count, nightly price, total paid, and current remedy/safety status are returned.
2. **Given** an identifier that does not match any reservation, **When** it is looked up, **Then** a clear not-found result is returned rather than an error that looks like a successful lookup.
3. **Given** a reservation not yet handed off to safety, **When** a message to its host is sent, **Then** a confirmation result is returned recording the attempt.

---

### Edge Cases

- A search is requested before the listings export has finished loading at server start — the system must not return partial or stale results as if they were complete.
- A hold is requested for a listing that passed an earlier search but has since been held by another reservation — the hold must be re-checked against current availability, not trusted from the earlier search.
- A studio-stay reservation (0 bedrooms) is searched — every listing satisfies the bedroom test regardless of its own bedroom count.
- A refund is requested for a reservation that was already refunded — a second refund for the same stay must be rejected.
- A hold is requested for a reservation that was already refunded for the same stay — the hold must be rejected (one remedy per stay, in either order).
- A reservation identifier with no matching listing anywhere in the export is searched — the result is an empty, clearly-labeled "no comparable listing" result, not an error.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST expose exactly six callable tools — `lookup_reservation`, `search_open_listings`, `hold_booking`, `issue_refund`, `message_host`, and `handoff_to_safety_agent` — each accepting a defined set of inputs and returning a small, consistently-shaped result.
- **FR-002**: Each tool's description, as presented to the agent calling it, MUST be drawn from the authoritative tool definitions, allowlist rules, and prohibitions recorded in `docs/ticket-handling-rules.md`, not written independently of that document.
- **FR-003**: At server start, the system MUST load the Lisbon Open Listings Export (16 Nov 2026) into memory, and `search_open_listings` and `hold_booking` MUST operate only against that loaded data.
- **FR-004**: `search_open_listings` MUST return only listings that pass every comparability test for the given reservation: full date coverage, party size fit, sufficient bedrooms, current availability, and a nightly price at or below 120% of the reservation's original nightly price, computed in exact decimal arithmetic (a listing exactly at the 120% ceiling passes; one cent above fails).
- **FR-005**: `search_open_listings` MUST NOT exclude a listing for being in a different neighbourhood; neighbourhood MAY only be used to order otherwise-passing results.
- **FR-006**: `hold_booking` MUST re-verify comparability for the requested listing against its current state at the moment of the hold, not rely on a result from an earlier search call.
- **FR-007**: `hold_booking` MUST reject a request against a listing that is not currently available, and on success MUST mark the listing unavailable so a later hold request against it is rejected.
- **FR-008**: `issue_refund` MUST reject any requested amount exceeding the reservation's recorded total paid, and MUST treat that recorded amount as given rather than recomputed from nightly price and night count.
- **FR-009**: The system MUST allow at most one remedy per reservation's stay: `issue_refund` MUST reject a reservation that already has a confirmed hold for the same stay, and `hold_booking` MUST reject a reservation that already has an issued refund for the same stay.
- **FR-010**: `handoff_to_safety_agent` MUST succeed for a reservation regardless of what the guest requested, and MUST record that reservation as under live safety handling from that point on.
- **FR-011**: Once a reservation is recorded as handed off to safety, `issue_refund`, `hold_booking`, and `message_host` MUST all reject further calls against that reservation, and MUST continue rejecting them regardless of any later call.
- **FR-012**: `lookup_reservation` MUST return, for a known reservation identifier, at minimum its check-in and check-out dates, party size, bedroom count, nightly price, total paid, and current remedy/safety status; for an unrecognized identifier it MUST return a clearly-labeled not-found result.
- **FR-013**: `message_host` MUST record an attempt to contact a reservation's host and return a result confirming whether that attempt was accepted.
- **FR-014**: Every tool call, whether it succeeds or is rejected, MUST return a result that lets the caller determine the outcome and, on rejection, the reason, without needing to parse free-form text or inspect logs.

### Key Entities

- **Reservation**: A guest's booked stay affected by the incident — identified by a reservation identifier, with check-in/check-out dates, party size, bedroom count, original nightly price, total paid, and its current remedy state (none, held, refunded) and safety-handoff state.
- **Open Listing**: A candidate Lisbon home available for rebooking — identified by a listing identifier, with its available date range, maximum guests, bedroom count, nightly price, current availability status, and neighbourhood.
- **Hold**: The result of successfully booking a reservation against a specific open listing, which makes that listing unavailable to every other reservation.
- **Host Message**: A record of an outbound contact attempt to a reservation's host.
- **Safety Handoff**: A record that a reservation has been escalated to a live safety agent, which permanently blocks further automated refund, hold, and host-contact actions for that reservation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across the full set of open listings, every comparability decision made by search matches the policy's worked example exactly: a listing priced at the 120% ceiling is included, and one priced one cent above it is excluded, with no exceptions.
- **SC-002**: No listing is ever held for more than one reservation at a time, verified across a full run of concurrent and sequential hold attempts.
- **SC-003**: No refund issued ever exceeds the reservation's recorded total paid, verified across every refund request made, including a reservation where total paid differs from nights × nightly price.
- **SC-004**: Every reservation that has been handed off to a safety agent receives zero refunds, zero holds, and zero host messages afterward, with no exceptions regardless of what the guest originally asked for.
- **SC-005**: For every tool call made — successful or rejected — the caller can determine the outcome and, when rejected, the reason, from the returned result alone, verified across at least one scenario per rejection reason described in this specification.

## Assumptions

- `message_host` is this feature's name for the host-contact tool that `docs/ticket-handling-rules.md` describes under a derived, renameable working name; its behavior follows that document's host-messaging rules.
- This feature covers only the six tools' own contracts and shared data/state; it does not cover the ticket classification, qualification, or routing logic that decides which agent calls which tool.
- Tracking cumulative uplift spend across all 60 tickets against the EUR 9,000 incident-wide budget is out of scope for these six tools; `hold_booking` enforces only the per-listing 120% price ceiling, which `docs/ticket-handling-rules.md` calls the binding limit on each booking.
- Whether the incident's midnight deadline is Lisbon local time or UTC does not affect this feature, since none of the six tools implements deadline or completion-time checking.
- The loaded listings data and each reservation's remedy/safety state are kept in memory for the life of one server run; persisting that state beyond the process is not required by this feature.
- Safety hand-off blocks `message_host` as well as `issue_refund` and `hold_booking`, matching the source document's rule that no agent may continue working a handed-off ticket in parallel, including contacting a host the guest may fear.
