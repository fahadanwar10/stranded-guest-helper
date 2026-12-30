# Phase 0 Research: Ticket-Handling Agents

All Technical Context fields were resolved without an open `NEEDS CLARIFICATION` marker. This
document records the decisions that needed justification, drawn from the current Claude API
documentation (Anthropic SDK, Tool Runner, MCP integration options).

## 1. Which agent-building surface to use

**Decision**: The Anthropic Python SDK's **Tool Runner** (beta, `client.beta.messages.tool_runner`)
with its **local MCP conversion helpers** (`anthropic.lib.tools.mcp.mcp_tool` /
`async_mcp_tool`), run four times per ticket-processing pass — once per agent role, each with its
own fixed `tools=[...]` list.

**Rationale**: Four options exist for building a Claude-powered agent: a hand-written manual
tool-use loop, the SDK's Tool Runner, the hosted Managed Agents platform, and the separate *Claude
Agent SDK* product. This feature needs a custom-tool agent with no filesystem/bash access, running
as a local batch job — "Custom agent with your own tools" maps directly to "Claude API + tool use,"
and the Tool Runner is the documented default for that case so nobody hand-writes the loop. The
Claude Agent SDK is a different, batteries-included coding-agent product (built-in
Read/Write/Edit/Bash/Grep) and is out of scope here — none of these four roles touches a
filesystem or shell. Managed Agents adds hosted deployment (a per-session sandbox) this feature
doesn't need: everything runs locally, synchronously, over a known, fixed 60-ticket batch.

Because our tool server (`001-booking-tools-mcp-server`) is a **local stdio MCP process**, not a
publicly reachable URL, the API's hosted `mcp_servers`/`mcp_toolset` connector (which requires
Anthropic's servers to open the connection themselves) is the wrong fit. The SDK documents exactly
this case: "Use these [local MCP conversion] helpers instead when you need local MCP servers... or
more control over the MCP connection." `mcp_tool()` converts each of the FastMCP server's tool
listings into a Tool-Runner-compatible tool backed by a live `ClientSession` against that stdio
process.

**Alternatives considered**:
- *Hand-written manual tool-use loop* — rejected; nothing about this feature needs control the Tool
  Runner's per-turn hooks don't already expose (no custom transport, no non-standard request
  shape), so the manual loop would only add code to maintain.
- *Hosted MCP connector (`mcp_servers` + `mcp_toolset`)* — rejected; it requires a server reachable
  by URL from Anthropic's infrastructure. Making the local FastMCP stdio server reachable that way
  would mean standing up and operating a public endpoint for a one-incident batch job, which is a
  much larger commitment than this feature calls for.
- *Claude Agent SDK* — rejected; it is a separate product for general-purpose coding/filesystem
  agents, and its own documentation says so explicitly. It brings built-in tools this feature has
  no use for and offers no particular advantage for a narrow, fixed-tool domain agent.
- *Managed Agents* — rejected; its value (persisted agent configs, a hosted per-session sandbox,
  scheduled runs) doesn't apply to a one-off local batch over a closed, already-collected
  60-ticket dataset.

## 2. Model choice

**Decision**: `claude-opus-5` for all four agents.

**Rationale**: This is the current default for agentic tool-use tasks requiring genuine judgment —
reading free-text guest messages in six languages, deciding ticket type, detecting five distinct
safety signals, and judging listing comparability — rather than a rote extraction/classification
task a cheaper model would suffice for. The incident's completion commitment and the cost of a
misclassified safety signal both argue against trading accuracy for a lower-cost model on this
batch; the 60-ticket set is also small enough that cost is not a material constraint.

**Alternatives considered**:
- *Claude Sonnet 5 / Haiku 4.5* — rejected as the default; these remain an option for a future
  cost-optimization pass once the agents are validated against the known answer key, but are not
  the right starting point for a first, correctness-critical implementation.

## 3. How tool-allowlist enforcement is made structural, not prompt-based

**Decision**: Each agent's Tool Runner call is given a `tools` list built once, before the call, by
a plain Python function (`allowlists.py`) that filters the full set of available tools — the
MCP-converted booking tools plus the new derived `@beta_tool` functions — down to exactly that
agent's `docs/ticket-handling-rules.md` §4 row. A tool outside that row is never included in the
request Claude sees.

**Rationale**: Spec FR-001 and User Story 2 require that a forbidden tool be structurally
unreachable, "not merely discouraged." Claude can only request a tool that was declared in the
request's `tools` array; a tool absent from that array cannot be named in a `tool_use` block at
all. Building each agent's list from a single, testable, pure function means the allowlist
guarantee (spec SC-003) can be verified without ever calling the model: assert the built list's
tool names equal the documented allowlist, for all four agents, as a fast unit test.

**Alternatives considered**:
- *One shared tool list for all four agents, with the system prompt instructing each not to use
  forbidden tools* — rejected outright; this is exactly the "told not to" approach the spec's User
  Story 2 exists to rule out, since an LLM's own judgment is precisely what cannot be trusted to
  enforce a hard boundary.
- *`tool_choice` restrictions or per-call validation after the fact* — rejected as the primary
  mechanism; validating after a forbidden call was already requested is a detection mechanism, not
  a prevention mechanism, and the spec requires the call to be impossible, not merely caught.

## 4. How triage hands a ticket to the next agent

**Decision**: `route_to_agent` is a derived tool the triage agent calls to *record* its routing
decision (ticket type, safety signals found, qualification result, destination agent); it does not
itself invoke another agent. A deterministic Python **orchestrator** reads that recorded decision
after triage's Tool Runner session ends and starts the next agent's own, separate Tool Runner
session for that ticket.

**Rationale**: The Claude API has no built-in mechanism for one agent session to hand control to
another mid-conversation; "routing" has to be something outside the model decides to act on. Doing
it in deterministic code also gives a second, independent place to enforce FR-013 (no agent but
triage ever sees a ticket already handed to safety) — the orchestrator can refuse to dispatch a
handed-off ticket to any downstream agent at all, rather than relying solely on each agent's own
restraint.

**Alternatives considered**:
- *A single agent session spanning all four roles, swapping its tool list mid-conversation* —
  rejected; even with the API's mid-conversation tool-change feature, this would blur the roles
  into one agent with a changing identity, which works against the spec's explicit framing of four
  distinct agents and makes the allowlist boundary harder to reason about (one session's history
  would carry context across roles that each agent is supposed to be scoped away from).
- *Agents calling each other as nested tool calls* — rejected; not a pattern the API supports
  directly, and it would reintroduce the "one shared surface" problem interception was meant to
  avoid.

## 5. Where classification's non-determinism sits, and how it's tested

**Decision**: `classify_ticket` is the only derived tool whose own logic is an LLM judgment call
(it is implemented as a prompt to the model within the triage agent's own reasoning, surfaced via
the tool call that records the result) rather than deterministic Python. Everything downstream of
that single decision point — comparability, price ceilings, refund caps, the ledger, the
allowlists — stays exactly as deterministic as `001-booking-tools-mcp-server` already made it.
Tests are split accordingly: the deterministic majority of this feature is covered by fast,
API-call-free `pytest` using stubbed classification results; the genuinely non-deterministic
classification step is checked separately, by a live batch run against the real 60-ticket set,
graded against the dataset's own `expected_outcome` answer key (spec SC-002) — never fed to the
classifier as input.

**Rationale**: This mirrors the project's existing split (fixture-based fast tests vs. the opt-in
real-data regression from `001-booking-tools-mcp-server`), and it keeps the one place this feature
introduces non-determinism as small and isolated as possible, per the user's explicit choice to
accept an LLM-based classifier over a keyword bank.

**Alternatives considered**:
- *Mocking the model in every test, including the live validation* — rejected; it would prove
  nothing about whether classification actually works, which is the one thing this decision
  genuinely needs validated against real data.
- *Asserting exact classification output in the fast suite* — rejected; LLM output isn't
  byte-reproducible, so an exact-match assertion in a fast, always-run suite would be flaky by
  construction.
