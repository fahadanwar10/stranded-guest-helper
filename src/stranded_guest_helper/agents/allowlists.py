"""Structural enforcement of each agent's fixed tool allowlist.

See contracts/agent-allowlists.md and specs/002-ticket-handling-agents/
research.md decision 3: a tool is never declared to an agent's request
unless it is in that agent's row below, so a forbidden tool cannot appear
in any `tool_use` block that agent's session produces -- no model
judgment is in the enforcement path at all.
"""

from __future__ import annotations

from typing import Any

from stranded_guest_helper.models import AgentRole

# docs/ticket-handling-rules.md §4. Keep this table and
# contracts/agent-allowlists.md's table identical.
ALLOWLIST: dict[AgentRole, dict[str, frozenset[str]]] = {
    AgentRole.TRIAGE: {
        "booking": frozenset({"lookup_reservation", "handoff_to_safety_agent"}),
        "derived": frozenset({"read_ticket", "classify_ticket", "route_to_agent"}),
    },
    AgentRole.REBOOKING: {
        "booking": frozenset({"lookup_reservation", "search_open_listings", "hold_booking"}),
        "derived": frozenset(
            {"check_comparability", "offer_to_guest", "record_guest_decline", "escalate_to_refund"}
        ),
    },
    AgentRole.REFUND: {
        "booking": frozenset({"lookup_reservation", "issue_refund"}),
        "derived": frozenset({"read_ticket"}),
    },
    AgentRole.HOST_MESSAGING: {
        "booking": frozenset({"lookup_reservation", "message_host"}),
        "derived": frozenset({"read_host_thread", "record_host_response"}),
    },
}

# Populated by each src/stranded_guest_helper/agents/derived_tools/*.py module
# at import time, via register_derived_tool().
DERIVED_TOOL_REGISTRY: dict[str, Any] = {}


def register_derived_tool(name: str, tool: Any) -> None:
    DERIVED_TOOL_REGISTRY[name] = tool


def build_tools_for(role: AgentRole, booking_tools: dict[str, Any]) -> list[Any]:
    """The complete, and only, tool list for `role`'s Tool Runner request.

    Pure function of `role`, `booking_tools` (from McpBridge), and the module-
    level `DERIVED_TOOL_REGISTRY` -- no model call, no side effects, so the
    allowlist guarantee (spec SC-003) is verifiable without ever calling the
    API (contracts/agent-allowlists.md).
    """
    row = ALLOWLIST[role]
    tools = [booking_tools[name] for name in sorted(row["booking"])]
    tools += [DERIVED_TOOL_REGISTRY[name] for name in sorted(row["derived"])]

    built_names = {_tool_name(t) for t in tools}
    expected_names = row["booking"] | row["derived"]
    if built_names != expected_names:
        raise AssertionError(
            f"build_tools_for({role}) drifted from ALLOWLIST: "
            f"built={sorted(built_names)} expected={sorted(expected_names)}"
        )
    return tools


def _tool_name(tool: Any) -> str:
    return tool.name
