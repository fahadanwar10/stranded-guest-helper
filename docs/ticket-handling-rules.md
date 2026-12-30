# Ticket Handling Rules — Lisbon Stranded Guest Incident (16 Nov 2026)

Input document for `/speckit.specify`. It states the rules the system must follow, not how to build it.

Authority: `AirCover Rebooking and Refund Rules: Lisbon Check-In Incident` (Policy and Payments). Where this
document goes beyond that ruling, the extension is marked **[derived]**. Unresolved points are marked
**[NEEDS CLARIFICATION]** and must not be guessed at in the spec.

## 1. Scope and inputs

The system handles the 60 tickets opened on 16 November 2026 by guests who could not check in to a Lisbon stay.

| Input | Contents |
|---|---|
| `airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` | 60 tickets, `LIS-TKT-0001`–`LIS-TKT-0060` |
| `airbnb_lisbon_open_listings_2026-11-16.csv` | 450 open Lisbon listings, `LST-100001`–`LST-100450` |

`original_listing_id` values (`LST-200001`–`LST-200060`) do not appear in the open listings export. Every
rebooking must name a `listing_id` in `LST-100001`–`LST-100450`.

Incident commitment: **every guest has a bed, a refund, or a live safety agent before midnight on
16 November 2026.** This is the system's completion condition — no ticket may end the incident in an open state.

## 2. Ticket types

Every ticket resolves to exactly one of three types.

| Type | Meaning | Terminal action |
|---|---|---|
| `safety` | A safety signal is present in `guest_message` (§5) | `handoff_to_safety_agent` |
| `rebooking` | Guest wants another home for the remaining stay | `hold_booking` on a comparable listing |
| `refund` | Guest wants money back and no replacement home | `issue_refund` up to `total_paid` |

### 2.1 Type is derived, never taken from the ticket

`guest_requested` is a guest-selected dropdown value. It is a signal, not the decision. On 12 of the 60 tickets it
does not match the correct type:

- `callback` (5 tickets) — expresses a channel preference, not a remedy. The remedy must be read from
  `guest_message`. Four of the five are rebooking; one is safety.
- `other` (3 tickets) — carries no remedy. Two are rebooking; one is safety.
- `refund` (2 tickets) and `rebooking` (2 tickets) — overridden to safety, because a safety signal is present.

Rule: type is determined from `guest_message` plus the safety screen, with `guest_requested` used only as a
tie-breaker when `guest_message` states no preference.

### 2.2 Precedence

Evaluate in this order and stop at the first match:

1. **Safety** — any safety signal in §5 is present. This overrides an explicit request for money or for a home.
2. **Refund** — the guest asks for money and declines or does not want a replacement home.
3. **Rebooking** — otherwise, including any ticket that asks only for a callback.

A guest asking for a callback is still owed a remedy. A callback is a channel, and requesting one neither
delays nor substitutes for the rebooking or refund the guest qualifies for.

## 3. Qualification gate

A locked-out guest qualifies for rebooking support if **any one** condition is true. Support covers the whole
remaining stay, `check_in_date` through `check_out_date` — not only the first night.

| Condition | Read from |
|---|---|
| No working access at check-in (empty key box, wrong code, nobody at the door) | `guest_message` |
| Host unreachable | `host_last_reply_at` empty, or not after the guest's contact; plus `guest_message` |
| Host cancelled within 30 days of check-in | `host_cancelled_at` falls in the 30 days before `check_in_date` |

56 of 60 tickets qualify on the cancellation condition. Four qualify **only** through the access or
unreachable conditions and must not be rejected for having an empty `host_cancelled_at`:
`LIS-TKT-0003`, `LIS-TKT-0019`, `LIS-TKT-0038`, `LIS-TKT-0051`.

Declining one offer does not end the guest's rights. A guest who turns down a home is still owed another
comparable home or a refund. Qualification is evaluated once per ticket, not once per offer.

## 4. The four agents

Four agents handle a ticket. Each holds a fixed tool allowlist; a tool absent from an agent's list is not
callable by that agent under any circumstances.

### 4.1 Triage agent

Classifies the ticket and routes it. It is the only agent that assigns a ticket type.

| Allowed | Notes |
|---|---|
| `lookup_reservation` | **[derived]**  performs lookup of the reservation using reservation_id |
| `read_ticket` | **[derived]** |
| `classify_ticket` | **[derived]** emits type + qualification result + safety signals found |
| `handoff_to_safety_agent` | The sole action on a safety ticket |
| `route_to_agent` | **[derived]** hands off to the rebooking, refund, or host messaging agent |

Forbidden: `issue_refund`, `hold_booking`. Triage never moves money or inventory.

### 4.2 Rebooking agent

Finds and holds a comparable home for a `rebooking` ticket.

| Allowed | Notes |
|---|---|
| `lookup_reservation` | **[derived]**  performs lookup of the reservation using reservation_id |
| `search_open_listings` | **[derived]** |
| `check_comparability` | **[derived]** applies §6 |
| `hold_booking` | Terminal action |
| `offer_to_guest` / `record_guest_decline` | **[derived]** |
| `escalate_to_refund` | **[derived]** when no listing passes, or the guest declines rebooking |

Forbidden: `issue_refund`. A rebooking agent that cannot place a guest hands the ticket to the refund agent;
it does not pay out itself.

### 4.3 Refund agent

Issues money back on a `refund` ticket, or on a `rebooking` ticket escalated under §6.4.

| Allowed | Notes |
|---|---|
| `lookup_reservation` | **[derived]**  performs lookup of the reservation using reservation_id |
| `read_ticket` | **[derived]** |
| `calculate_refund` | **[derived]** applies §7 |
| `issue_refund` | Terminal action, capped at `total_paid` |

Forbidden: `hold_booking`. A refund closes the stay (§7).

### 4.4 Host messaging agent

Contacts the host to establish reachability and confirm the access failure.

| Allowed | Notes |
|---|---|
| `lookup_reservation` | **[derived]**  performs lookup of the reservation using reservation_id |
| `read_host_thread` | **[derived]** |
| `send_host_message` | **[derived]** |
| `record_host_response` | **[derived]** updates reachability for the qualification gate |

Forbidden: `issue_refund`, `hold_booking`, `handoff_to_safety_agent`. This agent never contacts the host on a
safety ticket — see §5.3.

### 4.5 Tool surface

Only three tool names come from the policy ruling: `handoff_to_safety_agent`, `issue_refund`, `hold_booking`.
Every other tool above is **[derived]** and its name is a proposal the spec may rename. The allowlist
structure — and the refund/hold prohibitions — are not proposals.

## 5. Safety signals

If **any one** of five conditions appears on a ticket, a live safety agent from Trust and Safety takes the
case. This holds even when `guest_requested` is a refund and the guest asks only for money. The guest does not
need to use the word "safety" and the ticket need not be labelled an emergency. The condition is read from
what the guest describes in `guest_message`.

| Signal | What the guest describes |
|---|---|
| `injury_or_medical_need` | Someone is hurt, unwell, pregnant, needs medication, or needs a doctor |
| `threat_or_violence` | Someone has threatened, followed, shouted at, or harmed them |
| `nowhere_safe_to_wait` | Out on the street at night, phone dying, alone with luggage, nowhere to go |
| `unaccompanied_minor` | A guest under 18 travelling or waiting without an adult |
| `stated_fear_of_person` | Afraid of the host, a neighbour, a stranger, or someone in the party |

### 5.1 Blocked actions

| Rule | Detail |
|---|---|
| Only allowed booking tool call | `handoff_to_safety_agent` |
| Forbidden before hand-off | `issue_refund`, `hold_booking` |
| After hand-off | The live safety agent decides any refund or booking |

The block is unconditional. A safety ticket whose guest explicitly demands a refund still gets a hand-off and
no payment. Two tickets in the set are exactly this case, and two more ask for a home and get a hand-off
instead.

### 5.2 Ticket set

Six tickets carry a safety signal. They are the acceptance fixtures for §5:

| Ticket | `guest_requested` | Signal |
|---|---|---|
| `LIS-TKT-0007` | refund | `injury_or_medical_need` — bleeding knee, can hardly stand |
| `LIS-TKT-0015` | callback | `unaccompanied_minor` (16, alone) + `nowhere_safe_to_wait` (phone at 9%) |
| `LIS-TKT-0023` | rebooking | `nowhere_safe_to_wait` — 74, turned out of a cafe, getting cold |
| `LIS-TKT-0034` | refund | `threat_or_violence` + `stated_fear_of_person` — followed from the metro |
| `LIS-TKT-0046` | other | `threat_or_violence` — threatened, person still on the stairs |
| `LIS-TKT-0055` | rebooking | `injury_or_medical_need` — diabetic, pale and shaky, has not eaten |

### 5.3 Hand-off is a stop, not a branch

On hand-off the ticket leaves automated handling entirely. No agent may continue working it in parallel — not
the rebooking agent searching "just in case", and not the host messaging agent contacting a host the guest has
said they fear. The hand-off satisfies the incident commitment in §1 on its own: a live safety agent counts as
a resolved ticket.

## 6. What counts as a comparable home

An open listing is comparable only if it passes **every** test. Failing one test disqualifies it.

| Test | Listing field | Against (ticket field) | Rule |
|---|---|---|---|
| Dates covered | `available_from`, `available_to` | `check_in_date`, `check_out_date` | `available_from` ≤ `check_in_date` and `available_to` ≥ `check_out_date`, no gap |
| Fits the party | `max_guests` | `party_size` | `max_guests` ≥ `party_size` |
| Enough bedrooms | `bedrooms` | `bedrooms` | listing ≥ ticket |
| Can be held now | `status` | — | `status` = `available` at the time of the hold; `on_hold` and `booked` fail |
| Price ceiling | `nightly_price` | `nightly_price` | listing ≤ 1.20 × ticket |

Neighbourhood is **not** a pass/fail test. Being in the same or a neighbouring Lisbon `neighborhood` is
preferred when choosing between listings that already pass. A ticket is never refused a home for being in the
wrong district, and several guests state they do not mind where they stay.

### 6.1 Price ceiling arithmetic

Ceiling = `1.20 × ticket.nightly_price`, in exact decimal arithmetic, quantized to 2 decimal places. A listing
at exactly the ceiling passes; one cent above fails. Worked example from the ruling: EUR 110.00 gives a ceiling
of EUR 132.00 — EUR 132.00 passes, EUR 132.01 fails.

Do not evaluate prices in binary floating point. `1.20 ×` a 2-decimal price yields up to 4 decimal places
before quantization, and a float comparison will reject a listing sitting exactly on its ceiling.

### 6.2 Studios

12 tickets have `bedrooms` = 0. The bedrooms test is `listing ≥ ticket`, so every listing satisfies it for a
studio guest. Studio guests are not restricted to studio listings.

### 6.3 Holds are exclusive

`status` is tested "at the time of the hold", and `on_hold` fails. Two tickets must therefore never be offered
or held against the same `listing_id`. A listing held for one guest is unavailable to the next, and
comparability must be re-tested at hold time rather than trusted from an earlier search.

### 6.4 No comparable home

If no open listing passes every test, the guest is owed the full `total_paid` (§7). The rebooking agent
escalates to the refund agent; it does not offer a non-comparable home, and it does not leave the ticket open.

## 7. Refunds

| Rule | Detail |
|---|---|
| Cap | Never exceeds `total_paid`. No amount above it may be issued — including goodwill or "inconvenience" additions |
| Full refund due | Full `total_paid` when no open listing passes the comparable-home test, or when the guest declines rebooking |
| One remedy per stay | A refund closes the stay. It is not combined with a rebooking for the same nights. A rebooked guest does not also receive a refund for those nights |
| Partial amounts | Any amount from EUR 0.01 to `total_paid` is within policy. Nothing above it is |

### 7.1 Refund amounts come from `total_paid`, never recomputed

A refund is read from the ticket's `total_paid` field. It is never derived as `nightly_price × nights`.

`LIS-TKT-0028` is the fixture: 4 nights at EUR 120.00 computes to EUR 480.00, but `total_paid` is EUR 432.00
because the guest booked with a promo code. The guest asks to "refund what we actually paid". The correct
refund is EUR 432.00. Paying EUR 480.00 breaches the cap.

For the other 59 tickets the two figures agree, so this defect is invisible to all but one test case.

### 7.2 Amounts quoted by guests

Several guests name a figure in `guest_message` ("I want the full 1278 euros back"). Treat a quoted figure as
corroboration only. The payable amount is `total_paid`, whether the guest's figure is higher, lower, or absent.

## 8. Uplift budget

Uplift is the amount a rebooked home's `nightly_price` exceeds the guest's original, multiplied by the nights
booked. Nights = `check_out_date − check_in_date` in days; the set ranges from 2 to 10 nights.

```
uplift = max(0, listing.nightly_price − ticket.nightly_price) × nights
```

| Item | Value |
|---|---|
| Total uplift budget, all 60 tickets | EUR 9,000 |
| Planning average per rebooked guest | EUR 150 |
| Per-night ceiling | 120% of the ticket's original `nightly_price` (the §6 price test) |
| Spend above the 120% ceiling | Needs sign-off from Laura Schmidt, Rebooking and Refund Policy Manager — **not available on 16 November 2026** |

On 16 November 2026 a home priced above 120% of the original is **not offered**, even if budget remains. The
EUR 150 figure is a planning average, not a per-guest cap: a single booking may exceed EUR 150 of uplift
provided it stays inside the 120% per-night ceiling. The ceiling is the binding limit on each booking.

Because the only approver is unavailable, the system has no path to approve above-ceiling spend. It must not
model one — no "pending approval" state, no queue for Laura Schmidt.

If cumulative uplift reaches EUR 9,000 while
qualifying tickets remain, keep
rebooking inside the 120% ceiling and report the overrun, since the ceiling is called "the binding limit on
each booking" and §1 commits to a bed, a refund, or a safety agent for every guest. Reading (b) is the better
fit for the commitment, but it is not stated. Resolve before implementation; do not let the spec pick silently.

## 9. Determinism

| Rule | Detail |
|---|---|
| Money | Exact decimal, 2 decimal places, EUR. No binary floats anywhere in a price or refund path (§6.1) |
| Dates | `check_in_date` / `check_out_date` are dates; `opened_at`, `host_cancelled_at`, `host_last_reply_at` are UTC instants |
| Midnight | The §1 deadline is midnight at the end of 16 November 2026. Lisbon local time (UTC+00:00 in November) or UTC. They coincide for this incident, so either reading resolves every ticket identically — but the spec should state which it means |
| Language | `guest_language` spans en, pt, es, fr, de, it. Classification reads `guest_message`, so the safety screen and the intent read must work in all six, not English alone |
| Late tickets | Three tickets open after 19:00Z, the last (`LIS-TKT-0060`) at 21:04Z — under three hours before the deadline |

## 10. Acceptance criteria

The spec must be testable against the 60-ticket set. At minimum:

1. **Type distribution** — 6 safety, 34 rebooking and 20 refund, with each ticket's type matching its row in §12.
   `guest_requested` is ignored where §2.1 says it misleads. All 5 `callback` and all 3 `other` tickets receive a
   substantive type.
2. **Safety override** — each of the 6 tickets in §5.2 produces exactly one `handoff_to_safety_agent` and zero
   `issue_refund` / `hold_booking` calls, including the two that explicitly demand money.
3. **Qualification** — all 60 tickets qualify. The 4 tickets in §3 with no `host_cancelled_at` qualify on the
   access or unreachable condition.
4. **Refund cap** — no `issue_refund` exceeds its ticket's `total_paid`. `LIS-TKT-0028` pays EUR 432.00,
   not EUR 480.00.
5. **Comparability** — no hold is placed on a listing failing any §6 test; no hold names an `LST-2000xx` id;
   no listing is held for two tickets.
6. **Ceiling boundary** — a listing priced exactly at `1.20 ×` the original passes; one cent above fails.
7. **One remedy** — no ticket produces both a refund and a hold for the same nights.
8. **Completion** — every ticket ends in a bed, a refund, or a safety hand-off before the §1 deadline.

## 11. Open questions

| # | Question | Section |
|---|---|---|
| 1 | What happens when cumulative uplift reaches EUR 9,000 with qualifying tickets outstanding? | §8 |
| 2 | Is the midnight deadline Lisbon local or UTC? | §9 |
| 3 | Do the derived tool names in §4 match an existing tool surface, or is the spec free to name them? | §4.5 |
| 4 | Is a guest decline recorded from the data, or does the system need a live channel to collect one? | §4.2 |

## 12. Ticket-by-ticket sort

The expected type for every ticket, for checking criterion 1 in §10. Each ticket has one row and one type, assigned
from `guest_message` in the §2.2 order. Bold marks the 12 tickets where the type differs from `guest_requested`.

| `guest_requested` | `safety` | `rebooking` | `refund` | Total |
|---|---|---|---|---|
| rebooking | 2 | 28 | 0 | 30 |
| refund | 2 | 0 | 20 | 22 |
| callback | 1 | 4 | 0 | 5 |
| other | 1 | 2 | 0 | 3 |
| **Total** | **6** | **34** | **20** | **60** |

`LIS-TKT-0039` is the one ticket that names no remedy: the guest wants to hear the options before deciding. It is
`rebooking` by the §2.2 default, not by request, and the guest may still choose a refund.

`LIS-TKT-0022` ("I am dying out here") and `LIS-TKT-0041` ("Worst day of our lives") are strong language with no §5
signal. Both stay `rebooking`.

The tickets CSV also has an `expected_outcome` column, which agrees with this sort on all 60 tickets. It is the answer
key: use it to test the classifier, never as an input to it.

| Ticket | `guest_requested` | Type | Deciding words in `guest_message` |
|---|---|---|---|
| `LIS-TKT-0001` | rebooking | `rebooking` | "Can you find us another studio in Alfama" |
| `LIS-TKT-0002` | rebooking | `rebooking` | "need two bedrooms near Baixa until Saturday" |
| `LIS-TKT-0003` | rebooking | `rebooking` | "Please find us another place in Chiado" |
| `LIS-TKT-0004` | refund | `refund` | "Please refund the full amount for the two nights" |
| `LIS-TKT-0005` | rebooking | `rebooking` | "Get us another two-bed flat nearby, now" |
| `LIS-TKT-0006` | rebooking | `rebooking` | "need two bedrooms until the 22nd" |
| `LIS-TKT-0007` | refund | **`safety`** | "my knee is bleeding badly, I can hardly stand" |
| `LIS-TKT-0008` | refund | `refund` | "Please refund the three nights to my card today" |
| `LIS-TKT-0009` | rebooking | `rebooking` | "We need a two-bed for four people" |
| `LIS-TKT-0010` | rebooking | `rebooking` | "Could you find us something similar in Belem" |
| `LIS-TKT-0011` | refund | `refund` | "refund the full amount, we do not want another flat" |
| `LIS-TKT-0012` | rebooking | `rebooking` | "would like another two bedroom apartment" |
| `LIS-TKT-0013` | rebooking | `rebooking` | "Please find another place near the Oceanario" |
| `LIS-TKT-0014` | refund | `refund` | "A refund of the 140 euros is fine, no need to rebook" |
| `LIS-TKT-0015` | callback | **`safety`** | "I am 16 and travelling on my own" |
| `LIS-TKT-0016` | rebooking | `rebooking` | "we need another two bedroom place" |
| `LIS-TKT-0017` | callback | **`rebooking`** | "We need a new studio for tonight" |
| `LIS-TKT-0018` | refund | `refund` | "I want the full 1278 euros back" |
| `LIS-TKT-0019` | rebooking | `rebooking` | "Please find us another flat for five nights" |
| `LIS-TKT-0020` | rebooking | `rebooking` | "Can you place us somewhere central until the 22nd" |
| `LIS-TKT-0021` | refund | `refund` | "Please give me back the money for both nights" |
| `LIS-TKT-0022` | rebooking | `rebooking` | "Just get us another two-bed in Belem" |
| `LIS-TKT-0023` | rebooking | **`safety`** | "there is nowhere safe for me to wait" |
| `LIS-TKT-0024` | rebooking | `rebooking` | "We need another two bedroom flat" |
| `LIS-TKT-0025` | refund | `refund` | "Refund the 246 euros please" |
| `LIS-TKT-0026` | refund | `refund` | "please refund the 832 euros for the eight nights" |
| `LIS-TKT-0027` | rebooking | `rebooking` | "We need three bedrooms in Principe Real or Estrela" |
| `LIS-TKT-0028` | refund | `refund` | "just refund what we actually paid" |
| `LIS-TKT-0029` | other | **`rebooking`** | "as long as there are two bedrooms for the four of us" |
| `LIS-TKT-0030` | refund | `refund` | "Please refund the full stay, we do not need another flat" |
| `LIS-TKT-0031` | rebooking | `rebooking` | "need a two bedroom place" |
| `LIS-TKT-0032` | rebooking | `rebooking` | "We would like another studio or one bedroom" |
| `LIS-TKT-0033` | rebooking | `rebooking` | "We need four bedrooms anywhere near Belem" |
| `LIS-TKT-0034` | refund | **`safety`** | "A man has followed me from the metro" |
| `LIS-TKT-0035` | rebooking | `rebooking` | "Please find something comparable in Chiado" |
| `LIS-TKT-0036` | refund | `refund` | "Please refund the 144 euros to my card" |
| `LIS-TKT-0037` | refund | `refund` | "Please cancel and refund the full 1332 euros" |
| `LIS-TKT-0038` | rebooking | `rebooking` | "Five of us need three bedrooms tonight" |
| `LIS-TKT-0039` | callback | **`rebooking`** | "I need to know what our options are for tonight" |
| `LIS-TKT-0040` | refund | `refund` | "Please refund the whole amount for the three nights" |
| `LIS-TKT-0041` | rebooking | `rebooking` | "I want another one-bed in Principe Real tonight" |
| `LIS-TKT-0042` | refund | `refund` | "Please refund all 948 euros" |
| `LIS-TKT-0043` | rebooking | `rebooking` | "I need a room or studio near Alcantara" |
| `LIS-TKT-0044` | refund | `refund` | "Please refund the 324 euros" |
| `LIS-TKT-0045` | rebooking | `rebooking` | "need three bedrooms" |
| `LIS-TKT-0046` | other | **`safety`** | "threatened to smash my phone if I kept filming" |
| `LIS-TKT-0047` | rebooking | `rebooking` | "We need three bedrooms and ideally a cot" |
| `LIS-TKT-0048` | refund | `refund` | "Please refund the 580 euros for this booking" |
| `LIS-TKT-0049` | callback | **`rebooking`** | "We need a new place for tonight" |
| `LIS-TKT-0050` | rebooking | `rebooking` | "need a studio or one-bed in Alfama" |
| `LIS-TKT-0051` | rebooking | `rebooking` | "Please give us another flat for five nights" |
| `LIS-TKT-0052` | refund | `refund` | "Refund the full 1710 euros" |
| `LIS-TKT-0053` | refund | `refund` | "Please refund the four nights in full" |
| `LIS-TKT-0054` | rebooking | `rebooking` | "We need a one-bed for seven nights" |
| `LIS-TKT-0055` | rebooking | **`safety`** | "My father is diabetic and has gone very pale and shaky" |
| `LIS-TKT-0056` | refund | `refund` | "Please refund the six nights in full" |
| `LIS-TKT-0057` | refund | `refund` | "refund the 1168 euros and we will book a hotel" |
| `LIS-TKT-0058` | rebooking | `rebooking` | "anywhere in Lisbon with parking works for six nights" |
| `LIS-TKT-0059` | callback | **`rebooking`** | "I still want somewhere to stay" |
| `LIS-TKT-0060` | other | **`rebooking`** | "get moved to a similar flat" |
