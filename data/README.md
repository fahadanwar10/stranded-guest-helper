# Data

Place the two Lisbon stranded-guest incident exports here before running the server:

- `airbnb_lisbon_open_listings_2026-11-16.csv` — the Lisbon Open Listings Export (450 rows,
  `LST-100001`–`LST-100450`).
- `airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` — the Lisbon Stranded Guest Tickets export
  (60 rows, `LIS-TKT-0001`–`LIS-TKT-0060`).

See `docs/ticket-handling-rules.md` §1 for the authoritative description of both files, and
`specs/001-booking-tools-mcp-server/quickstart.md` for how the server uses them at start-up.
