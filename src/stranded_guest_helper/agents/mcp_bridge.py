"""Bridges the running FastMCP server (001's booking tools) into Anthropic
Tool-Runner-compatible async tools, in-process -- not a subprocess -- so every
agent and derived tool shares the exact same `state` singleton as the booking
tools themselves.

See specs/002-ticket-handling-agents/research.md decision 1: the SDK's local
MCP conversion helpers (`async_mcp_tool`) are used instead of the hosted
MCP connector, because the server is a local, in-process object, not a
publicly reachable URL.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from anthropic.lib.tools.mcp import async_mcp_tool
from fastmcp import Client

from stranded_guest_helper.models import UpliftLedgerEntry
from stranded_guest_helper.server import mcp as fastmcp_app
from stranded_guest_helper.state import State


def _parse_tool_result(content: Any) -> dict[str, Any] | None:
    """Best-effort parse of a tool's returned content blocks back to the
    dict the underlying FastMCP tool actually returned (see contracts/*.md
    in 001-booking-tools-mcp-server -- every booking tool returns a small
    JSON-serializable dict as its sole text content block).
    """
    if isinstance(content, list) and content and content[0].get("type") == "text":
        try:
            parsed = json.loads(content[0]["text"])
        except (ValueError, KeyError):
            return None
        return parsed if isinstance(parsed, dict) else None
    return None


class McpBridge:
    """Holds one open in-process FastMCP client session for a batch run."""

    def __init__(self, state: State) -> None:
        self._state = state
        self._client: Client | None = None
        self.booking_tools: dict[str, Any] = {}

    async def __aenter__(self) -> McpBridge:
        self._client = Client(fastmcp_app)
        await self._client.__aenter__()
        tools_result = await self._client.session.list_tools()
        self.booking_tools = {
            tool.name: self._wrap(tool.name, async_mcp_tool(tool, self._client.session))
            for tool in tools_result.tools
        }
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        if self._client is not None:
            await self._client.__aexit__(*exc_info)

    def _wrap(self, name: str, tool: Any) -> Any:
        """Attach the uplift-ledger side effect to `hold_booking` only.

        data-model.md "Who writes an entry": recording uplift spend is
        deterministic plumbing around a successful hold, not something the
        rebooking agent calls as its own tool, and not something the
        underlying `hold_booking` booking tool (001-booking-tools-mcp-server)
        is responsible for either.
        """
        if name != "hold_booking":
            return tool

        original_call = tool.call

        async def call_with_ledger(input: object) -> object:  # noqa: A002 (matches SDK's param name)
            result = await original_call(input)
            parsed = _parse_tool_result(result)
            if parsed and parsed.get("status") == "held":
                reservation = self._state.get_reservation(parsed["reservation_id"])
                listing = self._state.get_listing(parsed["listing_id"])
                if reservation is not None and listing is not None:
                    uplift = (
                        max(Decimal("0.00"), listing.nightly_price - reservation.nightly_price)
                        * reservation.nights
                    )
                    self._state.uplift_ledger.append(
                        UpliftLedgerEntry(
                            reservation_id=reservation.reservation_id,
                            uplift_amount=uplift,
                            recorded_at=datetime.now(UTC),
                        )
                    )
            return result

        tool.call = call_with_ledger
        return tool
