# Contract: Agent Tool Allowlists

**Source**: `docs/ticket-handling-rules.md` §4 (the four allowlist tables) | Spec: FR-001, User
Story 2, SC-003

This is the cross-cutting contract every one of the four agents and all nine derived tools sits
inside. It is not a callable tool itself — it is the rule that decides which tools are even
declared to each agent's Claude API request.

## The table

| Agent | Booking tools it may call | Derived tools it may call |
|---|---|---|
| `TRIAGE` | `lookup_reservation`, `handoff_to_safety_agent` | `read_ticket`, `classify_ticket`, `route_to_agent` |
| `REBOOKING` | `lookup_reservation`, `search_open_listings`, `hold_booking` | `check_comparability`, `offer_to_guest`, `record_guest_decline`, `escalate_to_refund` |
| `REFUND` | `lookup_reservation`, `issue_refund` | `read_ticket` |
| `HOST_MESSAGING` | `lookup_reservation`, `message_host` | `read_host_thread`, `record_host_response` |

Every tool not listed for a given agent is forbidden to it. In particular: `TRIAGE` and
`HOST_MESSAGING` never see `issue_refund` or `hold_booking`; `REBOOKING` never sees `issue_refund`;
`REFUND` never sees `hold_booking`; `HOST_MESSAGING` never sees `handoff_to_safety_agent`.

## Enforcement mechanism

`agents/allowlists.py` exposes one function:

```python
def build_tools_for(role: AgentRole) -> list[ToolLike]:
    ...
```

It takes the full set of available tools — the booking tools converted from the running FastMCP
server via `mcp_tool()`, plus the nine `@beta_tool`-decorated derived-tool functions — and returns
only the subset the table above lists for `role`. Each agent's Tool Runner call is constructed as:

```python
runner = client.beta.messages.tool_runner(
    model="claude-opus-5",
    tools=build_tools_for(role),   # the ONLY tools this request's `tools` array contains
    ...
)
```

Because `tools` is the complete set of tool declarations Claude receives for that request, a tool
missing from `build_tools_for(role)`'s result cannot appear in any `tool_use` block Claude
produces in that session — there is nothing for it to name. This is what makes the guarantee
structural rather than prompt-based (spec User Story 2): no instruction, system prompt, or model
judgment is in the enforcement path at all.

## Contract rules

- `build_tools_for` is a pure function of `role` and the fixed table above — it makes no model
  call and has no side effects, so it is fully unit-testable without spending an API call.
- For every `role`, `{t.name for t in build_tools_for(role)}` MUST exactly equal the union of that
  role's two table columns — no more, no fewer (spec SC-003).
- Adding a tool to one agent's allowlist in the future means editing this table and
  `allowlists.py` together; the table in this file and the one in `data-model.md` MUST stay
  identical, since both describe the same fixed mapping.
