# stranded-guest-helper

Two layers for the Lisbon stranded-guest incident (16 Nov 2026):

- A FastMCP server exposing six typed booking tools: `lookup_reservation`,
  `search_open_listings`, `hold_booking`, `issue_refund`, `message_host`, and
  `handoff_to_safety_agent` (`specs/001-booking-tools-mcp-server/`).
- Four Claude-powered agents (triage, rebooking, refund, host-messaging) that
  call those tools, each restricted to its own fixed allowlist
  (`specs/002-ticket-handling-agents/`).

See `docs/ticket-handling-rules.md` for the policy both implement.

## Setup

```bash
uv sync
```

Place the two source exports in `data/` (see `data/README.md`):

- `data/airbnb_lisbon_open_listings_2026-11-16.csv`
- `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`

For the agents, also set `ANTHROPIC_API_KEY` (or run `ant auth login`) --
only needed to actually call the agents, not to run the fast test suite.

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
- **price** -- `nightly_price <= 120% x the reservation's original nightly_price`, exact decimal,
  never a binary float (one cent over the ceiling fails)

Neighbourhood is never part of this test -- see `specs/001-booking-tools-mcp-server/contracts/search_open_listings.md`
for the full contract.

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
hands off directly and stops there.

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

## How this was built

Both features went through the same `speckit` cycle in Claude Code: `/speckit.specify` writes
`spec.md`, `/speckit-plan` writes the technical plan and design docs, `/speckit-tasks` writes the
ordered task list, `/speckit-implement` executes it. The full artifacts are under
`specs/001-booking-tools-mcp-server/` and `specs/002-ticket-handling-agents/`; the commands that
produced them, in order, were:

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
