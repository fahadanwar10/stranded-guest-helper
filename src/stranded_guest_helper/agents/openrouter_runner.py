"""Generic OpenAI-shaped tool-calling loop against OpenRouter.

See specs/003-ticket-run-report/research.md decision 1 and
contracts/openrouter_runner.md: OpenRouter's Chat Completions API is
OpenAI-shaped, not Anthropic-Messages-API-shaped, so this reuses the *same*
tool objects 002-ticket-handling-agents already builds (reading their
.name/.description/.input_schema/.func) through a different transport -- no
tool's own decision logic changes, only the harness driving it.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import os
from typing import Any

from openai import AsyncOpenAI, RateLimitError

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "anthropic/claude-haiku-4.5"
DEFAULT_RATE_LIMIT_RETRY_SECONDS = 20.0
MAX_RATE_LIMIT_RETRIES = 10


async def _create_with_rate_limit_retry(
    client: AsyncOpenAI, **kwargs: Any
) -> Any:
    """OpenRouter's new-account tier is limited to 20 requests/minute for
    some models; a 60-ticket batch comfortably exceeds that. Retry on 429
    rather than let one rate-limit hit abort the whole batch (the orchestrator
    has no other way to resume a ticket mid-agent).
    """
    for attempt in range(MAX_RATE_LIMIT_RETRIES):
        try:
            return await client.chat.completions.create(**kwargs)
        except RateLimitError as exc:
            if attempt == MAX_RATE_LIMIT_RETRIES - 1:
                raise
            retry_after = exc.response.headers.get("retry-after")
            wait_seconds = float(retry_after) if retry_after else DEFAULT_RATE_LIMIT_RETRY_SECONDS
            await asyncio.sleep(wait_seconds)
    raise AssertionError("unreachable")  # pragma: no cover


def _to_openai_tool(tool: Any) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.input_schema,
        },
    }


def _as_text(result: Any) -> str:
    """Normalize a tool's return value to plain text for a "tool" message.

    A derived tool's .func() already returns a JSON string
    (agents/_tool_result.py). An MCP-converted booking tool's .func()
    returns an Anthropic content-block list instead, e.g.
    [{"type": "text", "text": "..."}] -- extract the text from those.
    """
    if isinstance(result, str):
        return result
    if isinstance(result, list):
        texts = [block.get("text", "") for block in result if isinstance(block, dict)]
        if texts:
            return "".join(texts)
    return json.dumps(result)


async def _call_tool(tool: Any, arguments: dict[str, Any]) -> str:
    result = tool.func(**arguments)
    if inspect.isawaitable(result):
        result = await result
    return _as_text(result)


async def run_via_openrouter(
    system_prompt: str,
    tools: list[Any],
    user_message: str,
    model: str = DEFAULT_MODEL,
    max_iterations: int = 10,
) -> None:
    """Drive `tools` (whatever build_tools_for(role, booking_tools) already
    returned) through OpenRouter's Chat Completions API until the model
    stops requesting tool calls, per contracts/openrouter_runner.md.
    """
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = AsyncOpenAI(base_url=OPENROUTER_BASE_URL, api_key=api_key)
    tools_by_name = {tool.name: tool for tool in tools}
    openai_tools = [_to_openai_tool(tool) for tool in tools]

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]

    for _ in range(max_iterations):
        response = await _create_with_rate_limit_retry(
            client,
            model=model,
            messages=messages,
            tools=openai_tools,
        )
        choice = response.choices[0]
        message = choice.message

        if choice.finish_reason != "tool_calls" or not message.tool_calls:
            return

        messages.append(message.model_dump(exclude_none=True))

        for call in message.tool_calls:
            tool = tools_by_name[call.function.name]
            arguments = json.loads(call.function.arguments)
            result_text = await _call_tool(tool, arguments)
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result_text}
            )
