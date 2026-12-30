# Quickstart: Booking Tools MCP Server

Validates the feature end-to-end against the acceptance scenarios in `spec.md`. See
`data-model.md` for entity shapes and `contracts/*.md` for each tool's exact input/output.

## Prerequisites

- Python 3.12 (matches `.python-version`)
- The two incident CSVs present at:
  - `data/airbnb_lisbon_open_listings_2026-11-16.csv` (450 rows, `LST-100001`–`LST-100450`)
  - `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` (60 rows, `LIS-TKT-0001`–`LIS-TKT-0060`)
- Dependencies installed (`fastmcp`, `pytest`) — once `pyproject.toml` is updated by
  `/speckit-tasks`/implementation, run:
  ```bash
  uv sync   # or: pip install -e .
  ```

## Run the server

```bash
python -m stranded_guest_helper.server
```

The server loads both CSVs into memory before it starts serving tool calls (spec FR-003). If
either file is missing or fails to parse, the process MUST exit with a clear error before it
starts accepting connections — it must never start serving with a partially-loaded store (spec
Edge Cases).

## Validate each user story

Use FastMCP's in-process test client (`fastmcp.Client` against the server instance, or an
equivalent `pytest` fixture) rather than a separate subprocess, for all scenarios below.

### Story 1 — Find and hold a comparable home

1. Call `lookup_reservation("LIS-TKT-0001")` → confirm `status: "found"` with the reservation's
   dates, party size, bedrooms, and prices.
2. Call `search_open_listings("LIS-TKT-0001")` → confirm every returned listing satisfies
   `is_comparable` (`data-model.md`); confirm a listing priced at exactly 1.20× the original price
   is included and one priced one cent above is excluded (use/construct a fixture at that
   boundary, mirroring rules doc §6.1's EUR 110.00 → EUR 132.00 example).
3. Call `hold_booking("LIS-TKT-0001", <a listing_id from step 2>)` → confirm `status: "held"`.
4. Call `hold_booking` again for a **different** reservation against the **same** `listing_id` →
   confirm `status: "rejected"`, `reason: "listing_unavailable"` (spec SC-002).

### Story 2 — Issue a capped refund

1. Use `LIS-TKT-0028` (rules doc §7.1 fixture: `total_paid` EUR 432.00, though nights × nightly
   price computes to EUR 480.00).
2. Call `issue_refund("LIS-TKT-0028", "432.00")` → confirm `status: "refunded"`,
   `amount: "432.00"`.
3. Call `issue_refund("LIS-TKT-0028", "432.01")` on a fresh reservation at the same cap → confirm
   `status: "rejected"`, `reason: "amount_exceeds_total_paid"`.
4. Call `hold_booking` for a reservation already refunded in step 2 → confirm `status: "rejected"`,
   `reason: "already_has_remedy"` (spec SC-003, one-remedy-per-stay).

### Story 3 — Safety hand-off locks the reservation down

1. Use one of the six §5.2 fixtures, e.g. `LIS-TKT-0007` (guest asked for a refund; safety signal
   present).
2. Call `handoff_to_safety_agent("LIS-TKT-0007")` → confirm `status: "handed_off"`.
3. Call `issue_refund("LIS-TKT-0007", "<any amount>")` → confirm `status: "rejected"`,
   `reason: "safety_handoff"`.
4. Call `hold_booking("LIS-TKT-0007", "<any listing_id>")` → confirm `status: "rejected"`,
   `reason: "safety_handoff"`.
5. Call `message_host("LIS-TKT-0007", "<any message>")` → confirm `status: "rejected"`,
   `reason: "safety_handoff"`.
6. Repeat 3–5 for all six §5.2 tickets → confirm zero refunds, zero holds, zero host messages across
   all six (spec SC-004).

### Story 4 — Lookup and host contact

1. Call `lookup_reservation("LIS-TKT-9999")` (an identifier that does not exist) → confirm
   `status: "not_found"`.
2. Call `message_host("LIS-TKT-0001", "Checking if you're reachable.")` on a reservation not yet
   handed off to safety → confirm `status: "sent"`.

## Full regression

Run the full 60-ticket set from `docs/ticket-handling-rules.md` §12 through `lookup_reservation` +
`search_open_listings`/`handoff_to_safety_agent`/`issue_refund` as appropriate, and confirm against
§10's acceptance criteria:

```bash
pytest tests/integration -k full_ticket_set
```

Expect: 6 safety hand-offs (the exact §5.2 set), no `issue_refund` exceeding its `total_paid`, no
listing held for two reservations, no reservation with both a hold and a refund.
