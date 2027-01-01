# Contract: OpenRouter Tool-Calling Runner

**Source**: research.md decision 1 | Spec: enables FR-001 (the run itself)

A generic replacement for the Anthropic Tool Runner `002` uses, built on the `openai` SDK against
OpenRouter, driving the exact same tool objects `allowlists.build_tools_for(role, booking_tools)`
already returns.

## Function

```python
async def run_via_openrouter(
    system_prompt: str,
    tools: list[Any],       # whatever build_tools_for(role, booking_tools) returned
    user_message: str,
    model: str = "anthropic/claude-haiku-4.5",
    max_iterations: int = 10,
) -> None:
    ...
```

## Behavior

1. Convert each item in `tools` to an OpenAI-shaped tool entry by reading its existing `.name`,
   `.description`, and `.input_schema` — the same three attributes every `002` tool object
   (derived tool or MCP-converted booking tool) already exposes:
   ```json
   {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.input_schema}}
   ```
2. Call OpenRouter's Chat Completions endpoint (`POST /chat/completions` via the `openai` SDK's
   `base_url="https://openrouter.ai/api/v1"`) with `model`, the running `messages` list (starting
   with `{"role": "system", ...}` then `{"role": "user", "content": user_message}`), and the
   converted `tools`.
3. While the response's `finish_reason` is `"tool_calls"`:
   - Append the assistant message (including its `tool_calls`) to `messages`.
   - For each `tool_calls[]` entry: find the matching tool object by `name`, `json.loads` the
     `arguments` string, call `await tool.func(**arguments)` (every `002` tool is already async),
     and append `{"role": "tool", "tool_call_id": call.id, "content": <the tool's return value>}`
     to `messages`. `tools` must be re-sent on this follow-up call too (OpenRouter re-validates
     the schema on every call in the loop).
   - Call the API again with the updated `messages`.
   - Stop after `max_iterations` with no further tool call, to match the bound every other agent
     runner already has.
4. Return once `finish_reason` is no longer `"tool_calls"`.

## Contract rules

- Never re-derives or second-guesses a tool's decision — it only routes the model's tool-call
  requests to the same `.func()` each tool object already wraps, and returns whatever that
  returns. Identical behavior to calling the tool through `002`'s Anthropic-based harness; only
  the transport differs.
- `tools` passed in MUST already be the filtered, role-specific list `build_tools_for` produced —
  this function does not know about `AgentRole` or allowlists at all, keeping it a pure transport
  adapter, not a second place the allowlist guarantee could drift.
- Raises on a non-2xx response from OpenRouter (including an auth failure or an exhausted
  OpenRouter credit balance) rather than swallowing it — the caller (`report.py`) is what decides
  to keep going and write a partial report.
