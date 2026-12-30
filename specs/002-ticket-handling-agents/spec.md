# Feature Specification: Ticket-Handling Agents

**Feature Branch**: `002-ticket-handling-agents`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Build the four LLM-based ticket-handling agents described in
docs/ticket-handling-rules.md §4: triage, rebooking, refund, and host-messaging. Each agent is a
real LLM agent restricted to its own fixed tool allowlist from §4 (enforced so a tool absent from
an agent's list is never callable by it), calling the six booking tools from the
001-booking-tools-mcp-server feature plus the derived tools named in §4 (read_ticket,
classify_ticket, route_to_agent, check_comparability, offer_to_guest, record_guest_decline,
escalate_to_refund, read_host_thread, record_host_response). The triage agent's classification of
ticket type and the five safety signals (§5) is LLM-based, reading guest_message directly across
all six guest languages, not a keyword bank. Resolve these previously-open questions as fixed
decisions, not ambiguities: (1) when cumulative uplift spend reaches the EUR 9,000 budget (§8) with
qualifying tickets still outstanding, keep rebooking inside the 120% per-night ceiling and report
the overrun rather than stopping; (2) the §1 midnight deadline is Lisbon local time; (3) a guest's
decision to decline a rebooking offer (§4.2) is read from the existing ticket data, not collected
through a live channel."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Classify and route every ticket (Priority: P1)

A triage agent reads each of the 60 stranded-guest tickets, determines its true type from what the
guest actually describes, checks whether the guest qualifies for support, and hands the ticket to
the right downstream agent — with a safety signal always taking priority over whatever the guest
asked for.

**Why this priority**: Every one of the 60 tickets passes through triage first. A wrong
classification sends a guest to the wrong remedy, or — in the worst case — sends a guest with a
safety signal to a money or booking agent instead of a live safety responder.

**Independent Test**: Can be fully tested by running triage over the 60-ticket set and comparing
its type decision and routing destination for each ticket against the known answer key, including
every ticket where the guest's own dropdown choice disagrees with the correct type.

**Acceptance Scenarios**:

1. **Given** a ticket whose guest message asks for a replacement home in a language other than
   English, **When** triage classifies it, **Then** it is typed `rebooking` and routed to the
   rebooking agent, regardless of the language the message was written in.
2. **Given** a ticket where the guest's dropdown says "refund" but the guest's message describes a
   safety signal, **When** triage classifies it, **Then** it is typed `safety` and routed directly
   to hand-off, never to the refund agent.
3. **Given** a ticket whose guest message states no preference at all, **When** triage classifies
   it, **Then** the guest's dropdown choice is used only as the tie-breaker, and the ticket is
   still routed to a real remedy, not left unclassified.

---

### User Story 2 - A forbidden tool can never be called (Priority: P1)

An operator needs assurance that the triage, rebooking, refund, and host-messaging agents cannot
take an action outside their own fixed list of tools — not "the agent was told not to," but "the
agent has no way to."

**Why this priority**: The source policy is explicit that an agent's allowlist boundary holds
"under any circumstances." Because each agent is an independent LLM making its own judgment calls,
the only way to guarantee this is to make a forbidden action structurally unavailable, not merely
discouraged by instructions.

**Independent Test**: Can be fully tested by attempting, for each agent, to invoke every tool
outside its documented allowlist and confirming the attempt is rejected before it can take effect,
independent of what the agent "decided" to do.

**Acceptance Scenarios**:

1. **Given** the triage agent processing any ticket, **When** it is handling a ticket, **Then** it
   has no way to move money or place a hold — only to classify, read, hand off a safety ticket, or
   route to another agent.
2. **Given** the rebooking agent working a ticket, **When** it finishes its work, **Then** it has
   no way to issue a refund directly — only to hold a booking or escalate the ticket to the refund
   agent.
3. **Given** the refund agent working a ticket, **When** it finishes its work, **Then** it has no
   way to place a hold.
4. **Given** the host-messaging agent working a ticket, **When** it finishes its work, **Then** it
   has no way to issue a refund, place a hold, or hand a ticket to the safety agent.

---

### User Story 3 - Rebooking agent secures a bed or hands off to refund (Priority: P1)

For every ticket typed `rebooking`, a rebooking agent finds a genuinely comparable open listing and
holds it for the guest, or — if no listing qualifies, or the guest has already declined a
rebooking — hands the ticket to the refund agent so it still ends in a remedy.

**Why this priority**: 34 of the 60 tickets are rebooking tickets, and every refund-eligible
rebooking ticket (no match, or a decline) must still resolve. A rebooking agent that cannot place a
guest and does not hand off leaves the ticket open, breaking the incident's completion commitment.

**Independent Test**: Can be fully tested by running the rebooking agent over every `rebooking`
ticket and confirming each one ends either with exactly one held, comparable listing, or with a
hand-off to the refund agent — never left without either.

**Acceptance Scenarios**:

1. **Given** a `rebooking` ticket with at least one comparable open listing, **When** the rebooking
   agent works it, **Then** it holds one comparable listing and the ticket ends there.
2. **Given** a `rebooking` ticket for which no open listing passes every comparability test, **When**
   the rebooking agent works it, **Then** it hands the ticket to the refund agent rather than
   offering a non-comparable home or leaving the ticket open.
3. **Given** a `rebooking` ticket whose guest has already declined a rebooking per the existing
   ticket data, **When** the rebooking agent works it, **Then** it hands the ticket to the refund
   agent without re-offering a home.
4. **Given** cumulative uplift spend across all rebookings so far has already passed the EUR 9,000
   planning budget, **When** the rebooking agent evaluates a new qualifying listing priced within
   120% of the ticket's original nightly price, **Then** it still holds that listing and the
   overrun is reported, rather than stopping or queuing the booking.

---

### User Story 4 - Refund agent pays exactly the right amount (Priority: P1)

For every ticket typed `refund`, and every ticket handed to it by the rebooking agent, a refund
agent calculates and issues a refund that is never more than the guest actually paid.

**Why this priority**: 20 of the 60 tickets are refunds outright, plus every rebooking ticket that
has no comparable home or whose guest declined. Paying the wrong amount is a direct financial
error, and the source policy flags this as the one defect most likely to be invisible without a
specific test case.

**Independent Test**: Can be fully tested by running the refund agent over every `refund` ticket
and every rebooking ticket escalated to it, and confirming each refund amount exactly matches what
the guest paid — never recomputed from nightly price and nights.

**Acceptance Scenarios**:

1. **Given** a `refund` ticket, **When** the refund agent works it, **Then** it issues a refund
   equal to exactly what the guest paid for the stay.
2. **Given** a ticket where nights times nightly price would compute to a different figure than
   what the guest actually paid, **When** the refund agent calculates the refund, **Then** it uses
   what the guest actually paid, not the recomputed figure.
3. **Given** a ticket escalated to it from the rebooking agent, **When** the refund agent works it,
   **Then** it issues the refund the same way it would for a ticket typed `refund` directly.

---

### User Story 5 - Host-messaging agent supports the qualification check (Priority: P2)

For a ticket that cannot be confirmed as qualifying through a cancellation record alone, a
host-messaging agent contacts the host and records whether the host responds, so the triage
qualification check has what it needs.

**Why this priority**: Only 4 of the 60 tickets depend on this path (the rest already qualify
through the cancellation condition), and it supports qualification rather than delivering a remedy
itself, so it ranks behind the three remedy-delivering stories.

**Independent Test**: Can be fully tested by running the host-messaging agent against a ticket with
no cancellation record, and confirming a host-contact attempt is recorded and feeds back into
whether that ticket qualifies.

**Acceptance Scenarios**:

1. **Given** a ticket with no `host_cancelled_at` value, **When** the host-messaging agent contacts
   the host, **Then** the contact attempt and any response are recorded for the qualification
   check to use.
2. **Given** a ticket already handed off to the safety agent, **When** routing is evaluated,
   **Then** the host-messaging agent is never invoked for it.

---

### Edge Cases

- A ticket's guest message names a channel preference ("call me") but no remedy — triage must still
  derive a substantive type from the message, never leaving a ticket classified only as a callback
  request.
- A ticket's guest dropdown and guest-message-derived type disagree in every direction the source
  data contains: a dropdown of `callback` or `other` carrying no remedy signal, and a dropdown of
  `refund` or `rebooking` overridden to `safety` by a signal in the message.
- A ticket qualifies only through the access-failure or host-unreachable condition, with no
  `host_cancelled_at` value at all — it must not be rejected for that absence.
- A guest declines one rebooking offer per the ticket data — the ticket must still reach a second
  offer or a refund, never close as unresolved.
- A ticket is handed to the safety agent partway through processing — no other agent takes any
  further action on it afterward, including a host-messaging agent that might otherwise have
  contacted a host the guest fears.
- Two tickets are evaluated against the same listing in close succession — only one may end up
  holding it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST operate four distinct agents — triage, rebooking, refund, and
  host-messaging — each able to call only the tools on its own fixed list, with every other tool
  structurally unreachable to it, not merely discouraged.
- **FR-002**: The triage agent MUST be the only agent that assigns a ticket's type, and the only
  agent that hands a ticket directly to the safety agent.
- **FR-003**: The triage agent MUST derive a ticket's type from what the guest describes in their
  message, in whatever one of the supported languages it is written in, using the guest's dropdown
  selection only as a tie-breaker when the message itself states no preference.
- **FR-004**: The triage agent MUST evaluate, for every ticket, whether a safety signal is present
  before considering a request for money or for a home, and MUST route a ticket carrying a safety
  signal to hand-off regardless of what the guest otherwise asked for.
- **FR-005**: The triage agent MUST determine whether a guest qualifies for rebooking support using
  every condition the policy provides (access failure, host unreachable, or a qualifying
  cancellation), and MUST NOT reject a ticket for lacking one specific condition when another
  condition is satisfied.
- **FR-006**: The system MUST treat a guest's qualification as settled once per ticket; declining
  one offer MUST NOT revoke a guest's right to a further offer or a refund.
- **FR-007**: The rebooking agent MUST hold the first comparable open listing it finds for a
  qualifying ticket, and MUST escalate the ticket to the refund agent whenever no open listing
  passes every comparability test, or the guest has declined rebooking.
- **FR-008**: The rebooking agent MUST read a guest's decision to decline a rebooking offer from
  the existing ticket data; it MUST NOT depend on a live, interactive channel to collect that
  decision.
- **FR-009**: The rebooking agent MUST hold a qualifying listing whenever that listing's own price
  is within the policy's per-booking ceiling, even after the incident-wide planning budget has been
  exceeded by earlier bookings, and MUST report the amount by which cumulative spend exceeds that
  budget rather than pausing or queuing the booking for approval.
- **FR-010**: The refund agent MUST issue a refund equal to the amount the guest actually paid for
  the stay, never a different figure computed from nightly price and the number of nights.
- **FR-011**: The refund agent MUST handle a ticket escalated to it by the rebooking agent the same
  way it handles a ticket typed `refund` directly.
- **FR-012**: The host-messaging agent MUST record an attempt to contact a reservation's host and
  any response received, and that record MUST be available to the qualification check.
- **FR-013**: No agent other than the triage agent MUST ever be given a ticket that has already
  been handed to the safety agent; once handed off, a ticket MUST receive no further action from
  any of the other three agents.
- **FR-014**: The system MUST be able to show, for every one of the 60 tickets, which agent handled
  it, what type it was given, and what it ultimately ended in (a held home, an issued refund, or a
  safety hand-off), so the incident's completion commitment can be checked ticket by ticket.

### Key Entities

- **Agent**: One of the four roles (triage, rebooking, refund, host-messaging), each with a fixed,
  enforced list of the tools it may call and a description of the judgment calls it makes.
- **Classification Result**: Triage's determination for one ticket — its type (safety, rebooking,
  or refund), which safety signals (if any) were found, and whether it qualifies for rebooking
  support.
- **Routing Decision**: The record of which agent a ticket was handed to next, and when, including
  the unconditional hand-off a safety signal produces.
- **Uplift Ledger**: The running total of uplift spend across every held booking in the incident,
  tracked against the EUR 9,000 planning budget, and any amount by which that budget has been
  exceeded.
- **Host Contact Record**: One host-messaging agent's attempt to reach a reservation's host, and
  whether and when the host responded, feeding the qualification check's "host unreachable"
  condition.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every one of the 60 tickets ends in exactly one outcome — a held comparable home, an
  issued refund, or a safety hand-off — with none left open.
- **SC-002**: Triage's type decision matches the known correct type for all 60 tickets, including
  all 12 tickets where the guest's own dropdown choice disagrees with the correct type and all 6
  tickets carrying a safety signal.
- **SC-003**: Across all 60 tickets' processing, zero tool calls are made by any agent outside that
  agent's own documented list — in particular, zero refund or hold actions from triage or
  host-messaging, zero refund actions from rebooking, and zero hold actions from refund.
- **SC-004**: Every one of the 6 tickets handed to the safety agent receives zero further action
  from any other agent afterward, including the two that explicitly asked for money and the two
  that asked for a home.
- **SC-005**: Cumulative uplift spend is reported accurately against the EUR 9,000 budget, and every
  qualifying rebooking still completes within the per-booking price ceiling even after that budget
  is exceeded.
- **SC-006**: Each of the 4 tickets that qualify only through the access-failure or
  host-unreachable condition has a recorded host-contact attempt supporting that qualification.

## Assumptions

- This feature orchestrates the six booking tools already built in `001-booking-tools-mcp-server`
  (`lookup_reservation`, `search_open_listings`, `hold_booking`, `issue_refund`, `message_host`,
  `handoff_to_safety_agent`) plus the derived tools `docs/ticket-handling-rules.md` §4 names for
  each agent; it does not change those six tools' own contracts.
- "A real LLM agent" means each of the four roles is an independent LLM-driven agent that makes its
  own judgment calls (classification, comparability matching, when to escalate); the guarantee in
  User Story 2 is that its tool surface is bounded at the integration layer, not that its
  judgment is constrained — the agent decides *what* to do, the system decides *what it is allowed
  to do it with*.
- A guest's decision to decline a rebooking offer is read from the existing ticket data. The
  60-ticket historical set does not record an explicit decline event for any ticket, so in this
  batch the decline check always finds "no decline recorded" — the escalation path it feeds is
  still exercised by the no-comparable-listing case, which is present in the data.
- The incident's completion deadline (§1, Lisbon local time) is evaluated against the tickets' own
  recorded timestamps, not against wall-clock time while this system runs, since the incident's
  date (16 November 2026) has already passed.
- Triage's classification is produced by an LLM reading each ticket's message; its output is
  checked against the dataset's existing answer key for validation, but that answer key is never
  given to the classifying agent as an input.
- Processing the 60 tickets is a single batch run over the existing data, not a live intake queue;
  nothing in this feature depends on new tickets arriving after the incident.
