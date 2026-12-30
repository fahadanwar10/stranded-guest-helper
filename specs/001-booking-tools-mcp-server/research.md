# Phase 0 Research: Booking Tools MCP Server

All Technical Context fields were resolved without an open `NEEDS CLARIFICATION` marker. This
document records the decisions that needed justification rather than being self-evident from the
spec or the user's "use Python and FastMCP" instruction.

## 1. Where `lookup_reservation`'s data comes from

**Decision**: At server start, also load the Lisbon Stranded Guest Tickets export
(`airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`) into an in-memory reservation store, keyed
by reservation/ticket identifier. `lookup_reservation`, and every other tool's reservation-state
checks (remedy state, safety-handoff state), read and update this store.

**Rationale**: The feature's literal instruction only names the Lisbon Open Listings Export as
something loaded at start, because that's the one `search_open_listings`/`hold_booking` need. But
`lookup_reservation` (spec FR-012) must return check-in/out dates, party size, bedroom count,
nightly price, total paid, and remedy/safety status for a known identifier — none of that exists
anywhere unless reservation data is loaded from somewhere. `docs/ticket-handling-rules.md` §1 names
exactly one input that carries those fields: the stranded-guest tickets CSV. Loading it the same
way, at the same time, as the listings export is the smallest consistent extension of the user's
instruction, and it is the only data source the rules document defines.

**Alternatives considered**:
- *Pass reservation data into each tool call as input instead of loading it server-side* — rejected
  because `lookup_reservation`'s whole purpose is to hand back facts from an identifier; if the
  caller had to supply those facts there would be nothing to look up, and the one-remedy/safety
  state (FR-009, FR-011) would have nowhere durable to live across calls.
- *Fetch reservation data from a live API* — rejected; no such API is named anywhere in the spec or
  the rules document, and the incident's inputs are explicitly two static CSV exports.

## 2. Money and date arithmetic

**Decision**: Represent `nightly_price` and `total_paid` as `decimal.Decimal`, parsed straight from
the CSV string fields (never via `float()`). The 120% price ceiling is computed as
`(Decimal("1.20") * ticket.nightly_price).quantize(Decimal("0.01"))`, compared with `<=`. Dates are
parsed as `datetime.date`; timestamps (`host_cancelled_at`, `host_last_reply_at`) as timezone-aware
`datetime.datetime`.

**Rationale**: Spec FR-004/FR-008 and `docs/ticket-handling-rules.md` §6.1/§9 are explicit that
binary floats must never appear on a price or refund path, and give a worked boundary example
(EUR 110.00 → ceiling EUR 132.00 passes, EUR 132.01 fails) that a float comparison can get wrong at
the boundary. `Decimal` parsed directly from the CSV text avoids introducing any float round-trip.

**Alternatives considered**:
- *Store prices as integer cents* — workable and float-safe, but adds a conversion layer at every
  CSV read and tool boundary for no benefit over `Decimal`, which already prints and compares
  correctly at 2 decimal places.
- *`float` with manual epsilon comparison* — rejected outright; the rules document calls this out
  by name as the failure mode to avoid.

## 3. FastMCP tool typing and return shape

**Decision**: Each of the six tools is a plain Python function decorated with `@mcp.tool`, with
parameters as typed, validated arguments (reservation/listing identifiers as `str`, refund amount
as `Decimal` via a `pydantic`-validated type, etc.) and a return type of `dict[str, object]` built
by hand in each tool (e.g. `{"status": "held", "listing_id": ..., "reservation_id": ...}` or
`{"status": "rejected", "reason": "listing_unavailable"}`). FastMCP derives each tool's JSON
input schema from the function's type hints automatically.

**Rationale**: This directly matches the user's instruction ("six typed booking tools ... each
returns a small dict") and FastMCP's own idiom: typed function signatures for input validation,
plain dict returns for structured content. A fixed `{"status": ..., ...}` shape on every tool
satisfies spec FR-014 (callers can tell success from rejection, and why, from the result alone)
without needing a shared Pydantic response model that would add structure the user didn't ask for.

**Alternatives considered**:
- *Pydantic `BaseModel` return types instead of dict* — FastMCP supports this, but the user asked
  for "a small dict" explicitly; a hand-built dict is simpler and is still schema-described to the
  MCP client via FastMCP's output-schema inference.
- *One generic `call_tool(name, args)` dispatcher instead of six distinct functions* — rejected;
  it would hide each tool's distinct input shape and defeat the "six typed... tools" requirement.

## 4. Tool descriptions sourced from `docs/ticket-handling-rules.md`

**Decision**: Each `@mcp.tool` registration's `description` argument is a short string whose
wording is drawn from that tool's row/notes in `docs/ticket-handling-rules.md` §4 (allowed-tool
tables) and its governing section (§6 for `hold_booking`/`search_open_listings`, §7 for
`issue_refund`, §5 for `handoff_to_safety_agent`), including the hard constraints (refund capped at
`total_paid`, hold is a terminal action, hand-off blocks money/booking tools). Descriptions are
written once in `server.py` next to each tool and are not auto-generated from the markdown file at
runtime.

**Rationale**: Spec FR-002 requires descriptions to be *drawn from* the rules document, not
authored independently — but the rules document is prose for humans, not a machine-readable
manifest, and nothing in the spec asks for the server to parse the markdown file at runtime. Fixing
the wording in source, with each description traceable to the section it paraphrases, satisfies the
requirement while keeping the server self-contained.

**Alternatives considered**:
- *Parse `docs/ticket-handling-rules.md` at startup and extract description strings* — rejected as
  unnecessary indirection: the markdown is prose, not structured data, so "parsing" it would mean
  hand-written extraction logic with no behavioral benefit over writing the strings directly, and
  it would make the server depend on a docs file's exact heading/table structure at runtime.

## 5. Transport and run mode

**Decision**: The server runs as a standard FastMCP stdio server (`mcp.run()` with FastMCP's
default transport), started by running the package's `server.py` entry point.

**Rationale**: Neither the spec nor the user's instruction names a transport (HTTP, SSE, stdio).
FastMCP's default, and the standard way an MCP server is wired into a local MCP client, is stdio.
Nothing in this feature's scope (spec Assumptions: no persistence beyond the process, in-memory
state only) calls for a network transport.

**Alternatives considered**:
- *FastMCP's HTTP/SSE transport* — straightforward to add later if a remote client is needed, but
  out of scope now; no requirement calls for it.
