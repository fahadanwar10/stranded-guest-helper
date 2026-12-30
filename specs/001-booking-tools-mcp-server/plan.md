# Implementation Plan: Booking Tools MCP Server

**Branch**: `001-booking-tools-mcp-server` | **Date**: 2026-12-29 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Expose the six booking tools (`lookup_reservation`, `search_open_listings`, `hold_booking`,
`issue_refund`, `message_host`, `handoff_to_safety_agent`) from a Python FastMCP server. Each tool
is a typed FastMCP tool function that returns a small dict, with its MCP-visible description drawn
from `docs/ticket-handling-rules.md`. At process start the server loads the Lisbon Open Listings
Export into an in-memory store that `search_open_listings` and `hold_booking` read and mutate, and
loads the Lisbon Stranded Guest Tickets export into an in-memory reservation store that all six
tools share, so comparability, refund-cap, one-remedy-per-stay, and safety-lockout rules can be
enforced centrally and consistently across tool calls.

## Technical Context

**Language/Version**: Python 3.12 (pinned in `.python-version`)

**Primary Dependencies**: `fastmcp` (MCP server + typed tool definitions), `pydantic` (tool
input/output models, installed transitively with fastmcp), Python standard library `csv`,
`decimal`, and `datetime` for data loading and money/date arithmetic

**Storage**: None persistent. Both CSV exports are loaded into in-memory Python structures once at
server start; reservation remedy/safety state and listing hold state live only for the life of one
server process (per spec Assumptions)

**Testing**: `pytest`, using FastMCP's in-process client to call tools directly against a test
server instance (no transport/subprocess needed for contract and integration tests)

**Target Platform**: Local/server process exposing an MCP stdio server (FastMCP's default `run()`
transport), run on Linux or macOS

**Project Type**: Single project — a small Python package containing the MCP server and its tool
implementations

**Performance Goals**: Not a stated requirement; informally, a single `search_open_listings` call
over 450 listings and a single `hold_booking`/`issue_refund` call must complete well under 100ms,
since all data is in-memory and the dataset is small (450 listings, 60 reservations)

**Constraints**: All money values MUST use `decimal.Decimal` quantized to 2 places — no binary
floats on any price or refund path (spec FR-004, FR-008); all 60-ticket acceptance scenarios in
`docs/ticket-handling-rules.md` §10 must hold deterministically on repeated runs

**Scale/Scope**: One incident's data — 450 open listings (`LST-100001`–`LST-100450`) and 60
reservations/tickets (`LIS-TKT-0001`–`LIS-TKT-0060`); six tools total

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unedited template (all principle sections are
placeholders like `[PRINCIPLE_1_NAME]`) — this project has not ratified any constitution yet. There
are no principles to gate against, so this check has nothing to evaluate and is not a blocker.
Re-checked after Phase 1 design: still no ratified principles; still not a blocker.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-tools-mcp-server/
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
    ├── server.py            # FastMCP app: registers the six tools, starts the server
    ├── models.py            # Reservation, OpenListing, enums (RemedyState, ListingStatus)
    ├── money.py             # Decimal money helpers: ceiling calc, quantization, cap checks
    ├── data_loader.py        # CSV loaders for the listings export and the tickets export
    ├── state.py              # In-memory store shared by all tool calls for one server run
    └── tools/
        ├── __init__.py
        ├── lookup_reservation.py
        ├── search_open_listings.py
        ├── hold_booking.py
        ├── issue_refund.py
        ├── message_host.py
        └── handoff_to_safety_agent.py

data/
├── airbnb_lisbon_open_listings_2026-11-16.csv     # Lisbon Open Listings Export (450 rows)
└── airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv  # reservation/ticket source data

tests/
├── contract/     # one module per tool, asserting its FR-00x contract in isolation
├── integration/  # cross-tool scenarios: hold race, safety lockout, one-remedy-per-stay
└── unit/         # decimal ceiling arithmetic, CSV parsing, comparability predicates
```

**Structure Decision**: Single project (Option 1). This feature is one small Python package — a
FastMCP server plus its six tool implementations — with no frontend, no separate services, and no
database, so a single `src/stranded_guest_helper/` package with a `tools/` subpackage and the
standard `tests/{contract,integration,unit}` split is sufficient. `data/` holds the two source CSVs
the server loads at start, matching the inputs named in `docs/ticket-handling-rules.md` §1.

## Complexity Tracking

*No constitution violations to justify — see Constitution Check above.*
