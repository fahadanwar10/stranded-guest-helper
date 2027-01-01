# stranded-guest-helper

Three layers for the Lisbon stranded-guest incident (16 Nov 2026):

- A FastMCP server exposing six typed booking tools: `lookup_reservation`,
  `search_open_listings`, `hold_booking`, `issue_refund`, `message_host`, and
  `handoff_to_safety_agent` (`specs/001-booking-tools-mcp-server/`).
- Four Claude-powered agents (triage, rebooking, refund, host-messaging) that
  call those tools, each restricted to its own fixed allowlist
  (`specs/002-ticket-handling-agents/`).
- A results report that runs all 60 tickets through those agents via
  OpenRouter and saves a per-ticket, human-readable record in the repo
  (`specs/003-ticket-run-report/`).

See `docs/ticket-handling-rules.md` for the policy all three implement.

## Setup

```bash
uv sync
```

Place the two source exports in `data/` (see `data/README.md`):

- `data/airbnb_lisbon_open_listings_2026-11-16.csv`
- `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`

For the agents, also set `ANTHROPIC_API_KEY` (or run `ant auth login`) --
only needed to actually call the agents, not to run the fast test suite.
For the results report specifically, set `OPENROUTER_API_KEY` instead (see
below) -- that run goes through OpenRouter, not the Anthropic API directly.

## Run the server

```bash
python -m stranded_guest_helper.server
```

The server loads both CSVs into memory before serving any tool call, and
exits with a clear error if either file is missing or malformed.

### Verify the server's tools

```bash
uv run python -c "
import asyncio
from stranded_guest_helper.server import mcp
tools = asyncio.run(mcp.list_tools())
print([t.name for t in tools])
"
```

Prints the six tools the server exposes:

```
['search_open_listings', 'hold_booking', 'issue_refund', 'handoff_to_safety_agent', 'lookup_reservation', 'message_host']
```

`search_open_listings` is the one worth knowing in more detail: it returns only listings that
pass every one of these against the reservation, all at once --

- **dates** -- the listing's `available_from`/`available_to` fully cover the stay
- **party size** -- `max_guests >= party_size`
- **bedrooms** -- `bedrooms >= ticket.bedrooms` (always true for a studio ticket, `bedrooms = 0`)
- **available now** -- `status == available`; `on_hold` and `booked` listings are excluded
- **price** -- `nightly_price <= 120% x the reservation's original nightly_price`, exact decimal,
  never a binary float (one cent over the ceiling fails)

Neighbourhood is never part of this test.

That list is a restatement, not just an assertion -- here it is checked line by line against the
actual rule it claims to implement, `docs/ticket-handling-rules.md` §6 ("What counts as a
comparable home"):

| §6's test | What §6 requires | What `is_comparable()` checks (`src/stranded_guest_helper/tools/_comparability.py`) |
|---|---|---|
| Dates covered | `available_from <= check_in_date` and `available_to >= check_out_date` | `listing.available_from <= reservation.check_in_date and listing.available_to >= reservation.check_out_date` -- identical |
| Fits the party | `max_guests >= party_size` | `listing.max_guests >= reservation.party_size` -- identical |
| Enough bedrooms | `bedrooms >= ticket.bedrooms` (studios always pass, §6.2) | `listing.bedrooms >= reservation.bedrooms` -- identical |
| Can be held now | `status == available`; `on_hold`/`booked` fail | `listing.status is ListingStatus.AVAILABLE` -- identical |
| Price ceiling | `listing <= 1.20 x ticket`, exact decimal, quantized to 2dp (§6.1) | `passes_price_ceiling(...)`, built on `Decimal` -- identical, including the exact-cent boundary |
| Neighbourhood | explicitly **not** a pass/fail test | not referenced anywhere in `is_comparable()` -- matches by omission |

All six rows match. The one gap worth naming, because the table above can't show it: §6.3 requires
`status` to be checked "at the time of the hold," not at search time -- a listing `search_open_listings`
returned as available can be held by someone else a moment later. `search_open_listings` only
reflects the status at the moment it's called; the actual exclusivity guarantee comes from
`hold_booking` re-running this exact same `is_comparable()` check immediately before it holds
anything, which is what `specs/001-booking-tools-mcp-server/contracts/hold_booking.md` documents.
See `specs/001-booking-tools-mcp-server/contracts/search_open_listings.md` for the full contract.

## Run the agents over the full 60-ticket batch

```python
import asyncio
from stranded_guest_helper.server import load_state
from stranded_guest_helper.agents.orchestrator import dispatch_triage_for_all

load_state()
asyncio.run(dispatch_triage_for_all())
```

Each ticket is routed through triage, then whichever of rebooking,
refund, or host-messaging its classification calls for -- a safety signal
hands off directly and stops there. The call above drives the agents via the
Anthropic API directly (`ANTHROPIC_API_KEY`), on `claude-opus-5`.

## Generate the ticket run report (via OpenRouter)

```bash
uv run --env-file .env python scripts/run_ticket_report.py
```

Runs the same batch as above, but through **OpenRouter** instead of a direct
Anthropic key (`OPENROUTER_API_KEY` in `.env`), on `anthropic/claude-haiku-4.5`
-- a cheaper model than the Anthropic-direct agents use, chosen deliberately
for this run (see `specs/003-ticket-run-report/research.md` decision 2 for
the cost/quality tradeoff). `uv run` does not read `.env` on its own, hence
`--env-file .env`.

Saves `reports/ticket-run-report.md`: one row per ticket (ID, decision,
reason, expected outcome), followed by a Safety Summary confirming all six
known safety tickets (`LIS-TKT-0007`, `LIS-TKT-0015`, `LIS-TKT-0023`,
`LIS-TKT-0034`, `LIS-TKT-0046`, `LIS-TKT-0055`) were caught and that
`LIS-TKT-0041` (heated language, no real safety signal) was not. The report
is always overwritten whole, even if the run is interrupted partway through.

## Run the tests

```bash
uv run pytest
```

This is the fast suite: deterministic, no API calls, using fixture data in
`tests/fixtures/`. It needs no setup and no `ANTHROPIC_API_KEY`.

Two suites are excluded by default and run only when asked for:

- `tests/integration/test_full_ticket_set.py` -- the booking-tools-only
  regression against the real 60-ticket/450-listing export; skipped unless
  the real CSVs are under `data/`.
- `tests/live/test_full_ticket_set.py` (`@pytest.mark.live`) -- runs the
  real agents against the real Claude API over the real 60-ticket set and
  checks the result against the dataset's own answer key. Spends money and
  is non-deterministic by design (the classifier is LLM-based). Run
  explicitly:

  ```bash
  uv run pytest tests/live/test_full_ticket_set.py -m live
  ```

  Requires `ANTHROPIC_API_KEY` and the real CSVs under `data/`; skipped
  otherwise. `uv run` does **not** read a `.env` file on its own -- if the
  key lives in `.env` rather than being exported in the shell, pass it
  explicitly:

  ```bash
  uv run --env-file .env pytest tests/live/test_full_ticket_set.py -m live -v
  ```

- `tests/live/test_openrouter_full_run.py` (`@pytest.mark.live`) -- the same real-run check as
  above, but through OpenRouter: runs the real batch and asserts the resulting report's Safety
  Summary shows all six known safety tickets caught and zero false positives on `LIS-TKT-0041`.
  Requires `OPENROUTER_API_KEY` and the real CSVs under `data/`; skipped otherwise.

  ```bash
  uv run --env-file .env pytest tests/live/test_openrouter_full_run.py -m live -v
  ```

## How this was built

All three features went through the same `speckit` cycle in Claude Code: `/speckit.specify` writes
`spec.md`, `/speckit-plan` writes the technical plan and design docs, `/speckit-tasks` writes the
ordered task list, `/speckit-implement` executes it. The full artifacts are under
`specs/001-booking-tools-mcp-server/`, `specs/002-ticket-handling-agents/`, and
`specs/003-ticket-run-report/`; the commands that produced them, in order, were:

### `001-booking-tools-mcp-server`

```
/speckit.specify Build a FastMCP server with six typed booking tools (lookup_reservation,
search_open_listings, hold_booking, issue_refund, message_host, handoff_to_safety_agent). Each
tool returns a small dict and takes its description from ticket-handling-rules.md. Search and
hold read the Lisbon Open Listings Export (16 Nov 2026) at server start.
```

```
/speckit-plan use Python and FastMCP
```

```
/speckit-tasks
```

```
/speckit-implement
```

### `002-ticket-handling-agents`

```
/speckit.specify Build the four LLM-based ticket-handling agents described in
docs/ticket-handling-rules.md §4: triage, rebooking, refund, and host-messaging. Each agent is a
real LLM agent restricted to its own fixed tool allowlist from §4 (enforced so a tool absent from
an agent's list is never callable by it), calling the six booking tools from the
001-booking-tools-mcp-server feature plus the derived tools named in §4 (read_ticket,
classify_ticket, route_to_agent, check_comparability, offer_to_guest, record_guest_decline,
escalate_to_refund, read_host_thread, record_host_response). The triage agent's classification of
ticket type and the five safety signals (§5) is LLM-based, reading guest_message directly across
all six guest languages, not a keyword bank. Resolve these previously-open questions as fixed
decisions, not ambiguities: (1) when cumulative uplift spend reaches the EUR 9,000 budget (§8)
with qualifying tickets still outstanding, keep rebooking inside the 120% per-night ceiling and
report the overrun rather than stopping; (2) the §1 midnight deadline is Lisbon local time; (3) a
guest's decision to decline a rebooking offer (§4.2) is read from the existing ticket data, not
collected through a live channel.
```

```
/speckit-plan
```

```
/speckit-tasks
```

```
/speckit-implement
```

The five decisions in that `/speckit.specify` call (uplift overrun, Lisbon-local deadline, guest
decline read from data, LLM-based classification, and literal LLM agents rather than a
deterministic pipeline) were made in chat first, in response to the open questions
`docs/ticket-handling-rules.md` itself flags -- see that file's §8, §9, §4.2, and §4.5.

### `003-ticket-run-report`

```
/speckit.specify call `handoff_to_safety_agent` first for any ticket carrying a safety signal.
tickets that indicate safety are LIS-TKT-0055, LIS-TKT-0046, LIS-TKT-0034, LIS-TKT-0023,
LIS-TKT-0015, LIS-TKT-0007 and a ticket which only has heated words but no safety concern is
LIS-TKT-0041. run all 60 tickets and save a results report in the repo. For each ticket it
should show the ticket ID, the agents' decision, the reason, and your expected_outcome label.
End with a count of safety tickets caught or missed, and list any misses.
```

```
/speckit-plan
```

```
/speckit-tasks
```

```
/speckit-implement
```

Two decisions for this feature were made in chat, after the spec was written: use OpenRouter
(`OPENROUTER_API_KEY` in `.env`) instead of a direct Anthropic key for this run, and use
`claude-haiku-4.5` rather than `claude-opus-5` on OpenRouter, for cost -- see
`specs/003-ticket-run-report/research.md` decisions 1 and 2 for why each one isn't a drop-in
change (OpenRouter is OpenAI-shaped, not Anthropic-Messages-API-shaped) and what it trades away
(Haiku is weaker at the nuanced judgment this classifier needs, mitigated by the report's own
Safety Summary naming any miss explicitly rather than failing silently).
