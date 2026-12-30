# Tool Contract: `handoff_to_safety_agent`

**Source**: `docs/ticket-handling-rules.md` §4.1, §5 (safety signals), §5.1 (blocked actions), §5.3
(hand-off is a stop) | Spec: FR-010, FR-011

**Description shown to callers** (drawn from the rules document): "Hand a reservation off to a live
Trust & Safety agent. The sole automated action on a ticket carrying a safety signal. Succeeds
unconditionally, even if the guest explicitly asked for a refund or a home instead. From this call
onward, every refund, hold, and host-message attempt for this reservation is permanently blocked;
the live agent decides any refund or booking."

## Input

| Field | Type | Required | Notes |
|---|---|---|---|
| `reservation_id` | `str` | yes | |

## Output

### Success (`status: "handed_off"`)

```json
{
  "status": "handed_off",
  "reservation_id": "LIS-TKT-0007"
}
```

### Not found (`status: "not_found"`)

```json
{
  "status": "not_found",
  "reservation_id": "LIS-TKT-9999"
}
```

## Contract rules

- The only failure mode is an unknown `reservation_id`. There is no rejection for "already handed
  off" — calling it again on an already-handed-off reservation is idempotent and still returns
  `"handed_off"` (spec FR-010: succeeds "regardless of what the guest requested" and "regardless of
  what the reservation's prior state was").
- Never rejected by the reservation's current `remedy_state`: a reservation that is already `HELD`
  or `REFUNDED` can still be handed off (the rules document's safety override applies even after an
  earlier remedy; this tool does not re-open or reverse an existing hold/refund, it only sets the
  flag that blocks *future* money/booking/host-message calls).
- On success, sets `reservation.safety_handoff = True`. This is one-way: nothing in this tool
  surface ever sets it back to `False` (spec FR-011, `data-model.md` state transitions).
- Does not call, and does not require, `issue_refund`, `hold_booking`, or `message_host` to check
  anything before or after — each of those three tools independently checks `safety_handoff` on
  every call (see their own contracts), so the block holds even if they are called out of order.
