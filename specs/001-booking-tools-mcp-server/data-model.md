# Phase 1 Data Model: Booking Tools MCP Server

Derived from spec Key Entities, `docs/ticket-handling-rules.md` §1–§8, and the research decisions
in `research.md`. Types are the Python types `models.py` will use; money is always `Decimal`,
dates are `date`, instants are timezone-aware `datetime`.

## Enums

### `RemedyState`
A reservation's current remedy, tracked so `issue_refund` and `hold_booking` can enforce
"one remedy per stay" (spec FR-009).

| Value | Meaning |
|---|---|
| `NONE` | No hold and no refund yet issued |
| `HELD` | A `hold_booking` call has succeeded for this reservation |
| `REFUNDED` | An `issue_refund` call has succeeded for this reservation |

### `ListingStatus`
A listing's current availability, loaded from the CSV and mutated by `hold_booking`.

| Value | Meaning |
|---|---|
| `AVAILABLE` | Open for search and for holding |
| `ON_HOLD` | Held against a reservation; fails the §6 "can be held now" test |
| `BOOKED` | Not available; fails the §6 "can be held now" test |

### `ToolOutcome`
The `status` value every tool returns in its result dict (spec FR-014).

| Value | Used by |
|---|---|
| `"found"` / `"not_found"` | `lookup_reservation` |
| `"ok"` | `search_open_listings` (always succeeds; result list may be empty) |
| `"held"` / `"rejected"` | `hold_booking` |
| `"refunded"` / `"rejected"` | `issue_refund` |
| `"sent"` / `"rejected"` | `message_host` |
| `"handed_off"` | `handoff_to_safety_agent` (always succeeds — spec FR-010) |

A `"rejected"` result always carries a `reason` field (see Contracts).

## Entities

### `Reservation`
One of the 60 stranded-guest tickets, loaded from the tickets CSV at server start and held in the
in-memory reservation store for the life of the process.

| Field | Type | Notes |
|---|---|---|
| `reservation_id` | `str` | e.g. `LIS-TKT-0001`; primary key in the store |
| `check_in_date` | `date` | Start of the original stay |
| `check_out_date` | `date` | End of the original stay; `nights = (check_out_date - check_in_date).days` |
| `party_size` | `int` | Used against a listing's `max_guests` |
| `bedrooms` | `int` | Used against a listing's `bedrooms`; `0` for studio tickets (spec Edge Cases) |
| `nightly_price` | `Decimal` | Original nightly price; basis for the §6 120% ceiling |
| `total_paid` | `Decimal` | The refund cap; read as-is, never recomputed (spec FR-008) |
| `remedy_state` | `RemedyState` | Starts `NONE`; set by `hold_booking`/`issue_refund` |
| `held_listing_id` | `str \| None` | Set when `remedy_state == HELD` |
| `safety_handoff` | `bool` | Starts `False`; set `True` and never reset by `handoff_to_safety_agent` |

**Validation rules**:
- `check_out_date > check_in_date` (every ticket has at least 1 night).
- `total_paid >= 0`; `nightly_price >= 0`.
- `bedrooms >= 0`; `party_size >= 1`.

**State transitions** (`remedy_state`):
```
NONE --hold_booking succeeds--> HELD
NONE --issue_refund succeeds--> REFUNDED
HELD, REFUNDED --(any remedy tool)--> rejected, no transition (one remedy per stay)
```
`safety_handoff` is one-way: `False -> True` via `handoff_to_safety_agent`; once `True` it blocks
`issue_refund`, `hold_booking`, and `message_host` for that reservation permanently (spec FR-011),
independent of `remedy_state`.

### `OpenListing`
One of the 450 Lisbon listings, loaded from the listings CSV at server start.

| Field | Type | Notes |
|---|---|---|
| `listing_id` | `str` | e.g. `LST-100001`; primary key in the store |
| `available_from` | `date` | Must be `<= check_in_date` to cover the stay |
| `available_to` | `date` | Must be `>= check_out_date` to cover the stay |
| `max_guests` | `int` | Must be `>= party_size` |
| `bedrooms` | `int` | Must be `>= ticket.bedrooms` |
| `nightly_price` | `Decimal` | Must be `<= 1.20 * ticket.nightly_price`, quantized to 2dp |
| `status` | `ListingStatus` | Mutated to `ON_HOLD` by a successful `hold_booking` |
| `neighborhood` | `str` | Not a filter; used only to order otherwise-passing results (spec FR-005) |

**Validation rules**:
- `available_to >= available_from`.
- `max_guests >= 1`; `bedrooms >= 0`; `nightly_price >= 0`.

**State transitions** (`status`):
```
AVAILABLE --hold_booking succeeds--> ON_HOLD
ON_HOLD, BOOKED --hold_booking attempted--> rejected, no transition
```
This server never transitions a listing back to `AVAILABLE`; releasing a hold is out of scope (no
requirement describes it).

### `HostMessage` (derived record, not a standalone store)
The result of a `message_host` call. Not persisted as its own entity beyond the returned dict and,
optionally, a simple append-only log per reservation for traceability; no requirement needs it
queried back out by a different tool.

| Field | Type | Notes |
|---|---|---|
| `reservation_id` | `str` | Which reservation's host was contacted |
| `sent_at` | `datetime` | When the attempt was recorded |
| `message` | `str` | The content passed to the tool |

### Comparability check (derived, not stored)
Not an entity with identity — a pure function of `(Reservation, OpenListing)` used by both
`search_open_listings` and `hold_booking` (spec FR-004/FR-006), so the same logic backs the search
list and the hold-time re-check:

```
is_comparable(reservation, listing) =
    listing.available_from <= reservation.check_in_date
    and listing.available_to >= reservation.check_out_date
    and listing.max_guests >= reservation.party_size
    and listing.bedrooms >= reservation.bedrooms
    and listing.status == AVAILABLE
    and listing.nightly_price <= (Decimal("1.20") * reservation.nightly_price).quantize(Decimal("0.01"))
```

## In-Memory Store (`state.py`)

A single process-lifetime store holding:
- `reservations: dict[str, Reservation]` — loaded once at start from the tickets CSV.
- `listings: dict[str, OpenListing]` — loaded once at start from the listings export.

All six tools read and, where applicable, mutate this one store. No tool call persists anything
outside the running process (spec Assumptions).
