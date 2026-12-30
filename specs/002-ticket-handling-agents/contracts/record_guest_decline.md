# Derived Tool Contract: `record_guest_decline`

**Agents**: `REBOOKING` only | **Source**: `docs/ticket-handling-rules.md` §4.2 | Spec: FR-007,
FR-008

**Description shown to callers**: "Record whether the guest has already declined this offer,
based only on what is already in the ticket's own data — never ask the guest live. If nothing in
the ticket indicates a decline, record that none was found."

Like `classify_ticket`, this tool validates and records a conclusion rather than collecting one
interactively — it has no path to a live channel (spec FR-008). **Correction from an earlier
draft of this contract**: the rebooking agent's allowlist (`contracts/agent-allowlists.md`) does
not include `read_ticket` or any other tool that exposes `guest_message` — `lookup_reservation`
returns only dates, prices, and remedy/safety state. So under this feature's actual tool surface,
the rebooking agent has no way to observe guest sentiment at all, and is expected to call this tool
with `declined: false` every time, which is also the correct answer for every ticket in the
60-ticket historical set (none records an explicit decline). The `declined: true` path remains
part of this tool's contract — and is exercised directly in tests — so a future feature that does
give the rebooking agent message access has somewhere to report a real decline without a tool
change here.

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | |
| `listing_id` | `str` | yes | The listing from the matching `offer_to_guest` call |
| `declined` | `bool` | yes | The agent's reading of the ticket's own data |
| `evidence` | `str \| null` | yes | A short quote/paraphrase from `guest_message` if `declined` is `true`; `null` otherwise |

## Output

```json
{"status": "recorded", "reservation_id": "LIS-TKT-0001", "listing_id": "LST-100042", "declined": false}
```

```json
{"status": "rejected", "reservation_id": "LIS-TKT-0001", "listing_id": "LST-100042", "reason": "evidence_required_when_declined"}
```

`reason` on rejection is `reservation_not_found`, `no_matching_offer` (no prior `offer_to_guest`
call for this reservation/listing pair), or `evidence_required_when_declined`.

## Contract rules

- `declined: true` with no `evidence` is rejected — a decline must be traceable to something
  actually in the ticket data, not asserted without support.
- On `declined: true`, the rebooking agent's next action is `escalate_to_refund`, not a second
  `search_open_listings`/`hold_booking` attempt against the same decline (rules doc §3: a guest
  declining one offer is still owed a remedy, not a repeat of the same one).
- On `declined: false` (the expected case for every ticket in this batch), the rebooking agent
  proceeds to `hold_booking` for the offered listing.
