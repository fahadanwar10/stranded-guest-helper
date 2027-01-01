# Phase 0 Research: Ticket Run Report

## 1. Why the existing Anthropic Tool Runner can't just point at OpenRouter

**Decision**: Build a second, OpenRouter-specific tool-calling harness (`openrouter_runner.py`)
using the `openai` Python SDK, rather than pointing `anthropic.AsyncAnthropic(base_url=...)` at
OpenRouter.

**Rationale**: Checked OpenRouter's current docs directly rather than assuming. OpenRouter's main
API (`POST https://openrouter.ai/api/v1/chat/completions`) is explicitly OpenAI-Chat-Completions-
shaped, not Anthropic-Messages-API-shaped — different endpoint path, different request shape
(`tools[].function.{name,description,parameters}` vs. Anthropic's flat
`{name,description,input_schema}`), different response shape (`tool_calls[].function.arguments`
as a JSON-encoded *string* vs. Anthropic's parsed `tool_use.input` object), and a different
tool-result message shape (`{"role":"tool","tool_call_id":...}` vs. Anthropic's `tool_result`
content block keyed by `tool_use_id`). Pointing the `anthropic` SDK's `base_url` at a host serving
a structurally different API would not produce valid requests at all — this isn't the
"use the platform's dedicated client, not a `base_url` override" guidance that applies to
Anthropic's own first-party platforms (Bedrock/Vertex/Foundry); OpenRouter isn't one of those,
and no Anthropic-shaped endpoint exists there to point at.

**What makes this cheap rather than a rewrite**: the tool *objects* `002-ticket-handling-agents`
already builds — both the `@beta_async_tool`-decorated derived tools and the
`async_mcp_tool`-converted booking tools `allowlists.build_tools_for(role, booking_tools)`
returns — already expose `.name`, `.description`, `.input_schema`, and `.func` (confirmed by
inspecting the objects directly). That is exactly the information an OpenAI-shaped `tools=[...]`
entry needs (`{"type":"function","function":{"name":...,"description":...,"parameters":...}}`),
and `.func` is the plain async callable to invoke when the model calls it — no Anthropic-specific
behavior leaks into either. `openrouter_runner.py` is therefore a thin adapter plus a manual loop,
not a reimplementation of any tool's logic, and every agent's existing `SYSTEM_PROMPT` constant is
reused verbatim.

**Alternatives considered**:
- *`anthropic.Anthropic(base_url="https://openrouter.ai/api/v1")`* — rejected; confirmed the API
  shapes are incompatible, not just differently-hosted.
- *OpenRouter's own `openrouter_agent` Python package* (documented as a higher-level agentic-loop
  wrapper, comparable to Anthropic's Tool Runner) — rejected for now: it's a newer, less-established
  dependency this plan has no prior direct experience with, and the manual loop needed here is
  small (one request/response/tool-dispatch cycle, bounded by `max_iterations`) — not enough
  complexity to justify a dependency that can't be verified as thoroughly as `openai` itself.
  Worth revisiting if a second OpenRouter-backed feature needs the same loop again.
- *Rewriting the four agents' tool-calling logic by hand for OpenRouter, independent of `002`'s
  tool objects* — rejected; would duplicate every derived tool's schema and dispatch logic for no
  reason, and risks the two harnesses drifting apart.

## 2. Model choice on OpenRouter

**Decision**: `anthropic/claude-haiku-4.5` — confirmed present in OpenRouter's current model
catalog (fetched live, not assumed) — chosen explicitly by the user over `claude-opus-5` for
cost, at $1/$5 per 1M tokens vs. Opus 5's $5/$25 (80% cheaper).

**Rationale**: The user asked directly for a cheaper Anthropic model for this run. Offered Sonnet
5 (60% cheaper, still current-generation) as the safer cost/quality tradeoff given this feature's
core purpose is catching every one of six safety signals across six languages with zero false
negatives — Haiku-tier models are weaker at that kind of nuanced judgment call than Sonnet or
Opus. The user chose Haiku 4.5 anyway, which is a reasonable call *given this feature's own
design*: spec FR-004/FR-005/SC-002 already require the report to name every missed safety ticket
explicitly, so a Haiku-driven run that misses a signal doesn't fail silently — it produces a
report that says exactly which ticket was missed. The model choice is a cost/risk tradeoff the
report itself is built to catch, not one this plan has to guard against separately.

**Alternatives considered**:
- *`claude-sonnet-5`* — the recommendation; not chosen. Still available as a one-line change to
  `agents/report.py`'s `model=` default if a run's Safety Summary comes back with any miss.
- *`claude-opus-5`* (the original plan, before this cost directive) — superseded; the model string
  is now a parameter with a documented default, not hardcoded, so this isn't a one-way door.

## 3. Where "the reason" for each ticket's decision actually comes from

**Decision**: Add one field, `RoutingDecision.reason: str | None = None`, and have
`escalate_to_refund` store the `reason` argument it already accepts (`"no_comparable_listing"` or
`"guest_declined"`) onto the `RoutingDecision` it writes, instead of only returning it to the
model and discarding it afterward. Everything else the report needs to explain a decision is
already recorded: `ClassificationResult.safety_signals`/`.qualifying_condition` for safety and
qualification, `Reservation.held_listing_id` for a hold, and `issue_refund`'s own cap behavior
(the amount paid is always exactly `total_paid`, which needs no extra explanation).

**Rationale**: `003`'s spec explicitly assumes it "does not change how any agent or tool decides
anything" — this field doesn't; `escalate_to_refund`'s decision logic is untouched, only one
value it was already given is now kept instead of dropped. Every other terminal state's "reason"
is reconstructible read-only from fields `002` already persists, so this is the one genuine gap,
not a sign that more logging needs adding throughout.

**Alternatives considered**:
- *Instrument every booking-tool call (`hold_booking`, `issue_refund`,
  `handoff_to_safety_agent`) in `mcp_bridge.py` to append to a new audit log, the same way the
  uplift-ledger side effect already wraps `hold_booking`* — rejected as unnecessary once each
  terminal state turned out to be reconstructible from existing fields; would have meant touching
  a well-tested file for no behavioral gain.

## 4. Report format and location

**Decision**: A single Markdown file, `reports/ticket-run-report.md`, overwritten on every run —
one table row per ticket (ID, decision, reason, expected-outcome label), followed by a "Safety
Summary" section.

**Rationale**: Markdown reads directly in the repository and in any code review, needs no extra
tooling to open, and matches every other human-facing document already in this project
(`docs/`, `specs/*/*.md`). A fixed filename, overwritten each run, matches spec FR-009 directly
("running the report again... without silently merging") without needing a timestamp-parsing
convention for "find the latest one."

**Alternatives considered**:
- *CSV* — rejected; harder to read directly in a PR diff, and the report mixes a per-ticket table
  with a prose summary section, which CSV has no good place for.
- *Timestamped filenames (keep every run)* — rejected; spec.md's Assumptions section already
  settled on "a single current report," and a growing pile of timestamped reports is exactly the
  "silently merge" ambiguity FR-009 was written to rule out.

## 5. Surviving a partial run

**Decision**: `run_batch_and_write_report()` wraps the batch call in `try`/`finally`, writing the
report from whatever `state` holds in the `finally` block regardless of whether the batch
completed or raised.

**Rationale**: `state` is mutated incrementally as each ticket resolves (`002`'s existing design),
so a crash partway through — exactly what happened earlier in this project when the direct
Anthropic account ran out of credits mid-batch — still leaves every already-completed ticket's
decision intact in memory. Writing from `state` in `finally`, not only on clean return, is what
satisfies spec FR-008 ("the report MUST still be produced for whichever tickets did complete").
