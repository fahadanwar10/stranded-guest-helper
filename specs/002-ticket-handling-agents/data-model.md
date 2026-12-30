# Phase 1 Data Model: Ticket-Handling Agents

Extends `specs/001-booking-tools-mcp-server/data-model.md`. `Reservation`, `OpenListing`,
`RemedyState`, `ListingStatus`, and the `is_comparable` predicate are unchanged and reused as-is;
only the additions below are new to this feature. Types are the Python types `models.py` will use;
money stays `Decimal`, dates stay `date`, instants stay timezone-aware `datetime`.

## Extension: `Reservation`

Five fields are added, all sourced from the tickets CSV columns this feature newly reads (see
`001-booking-tools-mcp-server`'s `data_loader.py`, which previously skipped them as out of scope):

| Field | Type | Notes |
|---|---|---|
| `guest_message` | `str` | Free text, in one of six languages; the sole input to `classify_ticket` |
| `guest_requested` | `str` | The guest's dropdown choice (`rebooking`, `refund`, `callback`, `other`); a tie-breaker only (spec FR-003) |
| `host_cancelled_at` | `datetime \| None` | UTC instant; one of the three qualification conditions (rules doc §3) |
| `host_last_reply_at` | `datetime \| None` | UTC instant; used with `host_cancelled_at` for the "host unreachable" condition |
| `guest_language` | `str` | One of `en`, `pt`, `es`, `fr`, `de`, `it`; informational — `classify_ticket` reads `guest_message` directly regardless of this field |

No new validation rules beyond `001-booking-tools-mcp-server`'s existing ones; these fields may be
empty (`host_cancelled_at`/`host_last_reply_at` are `None` for several tickets by design — rules
doc §3).

## New Enums

### `TicketType`
Triage's type decision (spec Key Entity: Classification Result).

| Value | Meaning |
|---|---|
| `SAFETY` | A safety signal is present; overrides any other signal (rules doc §2.2) |
| `REBOOKING` | Guest wants another home for the remaining stay |
| `REFUND` | Guest wants money back, no replacement home |

### `SafetySignal`
One of the five signals `classify_ticket` may find (rules doc §5).

| Value |
|---|
| `INJURY_OR_MEDICAL_NEED` |
| `THREAT_OR_VIOLENCE` |
| `NOWHERE_SAFE_TO_WAIT` |
| `UNACCOMPANIED_MINOR` |
| `STATED_FEAR_OF_PERSON` |

### `AgentRole`
The four agent identities (spec Key Entity: Agent).

| Value |
|---|
| `TRIAGE` |
| `REBOOKING` |
| `REFUND` |
| `HOST_MESSAGING` |

## New Entities

### `ClassificationResult`
Triage's determination for one ticket, recorded by the `classify_ticket` derived tool.

| Field | Type | Notes |
|---|---|---|
| `reservation_id` | `str` | Which ticket this classifies |
| `ticket_type` | `TicketType` | The §2.2-ordered decision |
| `safety_signals` | `list[SafetySignal]` | Empty unless `ticket_type == SAFETY` |
| `qualifies` | `bool` | Result of the §3 qualification gate |
| `qualifying_condition` | `str` | Which of the three §3 conditions qualified it, for audit (e.g. `"host_cancelled_within_30_days"`, `"no_working_access"`, `"host_unreachable"`) |

**Validation**: `safety_signals` is non-empty if and only if `ticket_type == SAFETY` (rules doc §5:
any one signal present forces `SAFETY`, and `SAFETY` is only ever reached because a signal was
found).

### `RoutingDecision`
Recorded by `route_to_agent`; read by the orchestrator to decide what runs next (spec Key Entity:
Routing Decision).

| Field | Type | Notes |
|---|---|---|
| `reservation_id` | `str` | |
| `destination` | `AgentRole` | Which agent the orchestrator must dispatch to next |
| `decided_at` | `datetime` | For the audit trail (FR-014) |

**Validation**: `destination` is one of `REBOOKING` or `REFUND` only — never `TRIAGE` (triage
cannot route to itself) and never `HOST_MESSAGING`. Host-messaging is not something triage routes
to: the orchestrator invokes it as a deterministic pre-step, purely from the ticket's own data
(`host_cancelled_at` absent or outside the 30-day window), before triage ever runs, so that
`check_qualification`'s "host unreachable" condition already has an answer by the time
`classify_ticket` runs. A ticket whose `ClassificationResult.ticket_type == SAFETY` MUST have
`destination` unset, because safety tickets go straight to `handoff_to_safety_agent` (an existing
booking tool triage already has on its allowlist) rather than through routing at all (rules doc
§5.3: hand-off is a stop, not a branch).

### `UpliftLedgerEntry`
One rebooking's contribution to the running incident-wide total (spec Key Entity: Uplift Ledger).

| Field | Type | Notes |
|---|---|---|
| `reservation_id` | `str` | |
| `uplift_amount` | `Decimal` | `max(0, listing.nightly_price - ticket.nightly_price) * nights` (rules doc §8 formula) |
| `recorded_at` | `datetime` | |

The ledger itself is the running sum of every entry's `uplift_amount`, tracked in `state.py`
alongside the EUR 9,000 budget constant. `cumulative_uplift - 9000` (floored at 0) is the overrun
the rebooking agent reports once the budget is exceeded (spec FR-009); this is a derived value, not
a stored field.

**Who writes an entry**: not a derived tool the agent calls — the user's feature description does
not name one, and nothing about computing uplift needs a model's judgment. Instead, the thin
wrapper that converts `001-booking-tools-mcp-server`'s `hold_booking` MCP tool for the rebooking
agent (`mcp_bridge.py`) appends an `UpliftLedgerEntry` as a side effect whenever that underlying
call succeeds, using the held listing's and reservation's own prices — the same values `hold_booking`
already validated. This keeps ledger bookkeeping deterministic plumbing, invisible to the agent,
consistent with how `001-booking-tools-mcp-server` kept money arithmetic out of agent judgment
entirely.

### `HostContactRecord`
Extends `001-booking-tools-mcp-server`'s `HostMessage` with the response side (spec Key Entity:
Host Contact Record). Where `HostMessage` recorded only the outbound attempt, this feature's
`read_host_thread`/`record_host_response` derived tools also need the host's reply, to feed the
qualification gate's "host unreachable" condition.

| Field | Type | Notes |
|---|---|---|
| `reservation_id` | `str` | |
| `contacted_at` | `datetime` | When `send_host_message`/`message_host` was called for this reservation |
| `host_responded` | `bool` | Whether any response was recorded |
| `responded_at` | `datetime \| None` | Set only if `host_responded` |

**Derivation of "host unreachable"**: per rules doc §3, a reservation's host is unreachable if
`host_last_reply_at` (from the ticket data) is empty, or not after the guest's contact — this
record is what the host-messaging agent produces live, during this batch, to *supplement* that
historical field when a ticket's own `host_last_reply_at` doesn't settle the question on its own.

## Agent Allowlists (not stored data — a fixed table)

`allowlists.py` encodes this table as plain Python data; it is not an entity with persisted state,
but it is the one piece of "data" every contract in this feature depends on, so it is recorded here
for traceability back to `docs/ticket-handling-rules.md` §4.

| Agent | Booking tools (from `001-booking-tools-mcp-server`) | Derived tools (new) |
|---|---|---|
| `TRIAGE` | `lookup_reservation`, `handoff_to_safety_agent` | `read_ticket`, `classify_ticket`, `route_to_agent` |
| `REBOOKING` | `lookup_reservation`, `search_open_listings`, `hold_booking` | `check_comparability`, `offer_to_guest`, `record_guest_decline`, `escalate_to_refund` |
| `REFUND` | `lookup_reservation`, `issue_refund` | `read_ticket` |
| `HOST_MESSAGING` | `lookup_reservation`, `message_host` | `read_host_thread`, `record_host_response` |

Only the nine derived tools the feature description names are built. The refund agent does not get
a separate `calculate_refund` tool even though `docs/ticket-handling-rules.md` §4.3 names one:
`001-booking-tools-mcp-server`'s `issue_refund` already reads `total_paid` as-is and caps at it
(that feature's FR-008), so there is no separate calculation left to derive — the refund agent's
`read_ticket` call surfaces `total_paid`, and `issue_refund` is called with that amount directly.
`check_comparability` is a thin derived wrapper that applies §6 using
`001-booking-tools-mcp-server`'s existing `_comparability.py`, so that logic is never duplicated or
re-implemented at a different precision.
