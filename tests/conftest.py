import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from stranded_guest_helper.agents import allowlists
from stranded_guest_helper.data_loader import load_listings, load_reservations
from stranded_guest_helper.server import mcp, state

FIXTURES_DIR = Path(__file__).parent / "fixtures"

# The complete tool catalog from docs/ticket-handling-rules.md §4, used by
# tests that exercise build_tools_for against a synthetic registry rather
# than the real derived-tool implementations (see
# contracts/agent-allowlists.md: the mechanism is testable independent of
# whether every real derived tool exists yet).
ALL_BOOKING_TOOL_NAMES = {
    "lookup_reservation",
    "search_open_listings",
    "hold_booking",
    "issue_refund",
    "message_host",
    "handoff_to_safety_agent",
}
ALL_DERIVED_TOOL_NAMES = {
    "read_ticket",
    "classify_ticket",
    "route_to_agent",
    "check_comparability",
    "offer_to_guest",
    "record_guest_decline",
    "escalate_to_refund",
    "read_host_thread",
    "record_host_response",
}


@pytest.fixture(autouse=True)
def reset_state():
    """Reload fresh fixture data into the shared in-memory state before each test.

    `state` is a process-global singleton (data-model.md "In-Memory Store"), so
    without this, a hold/refund/hand-off in one test would leak into the next.
    """
    state.listings = load_listings(FIXTURES_DIR / "listings_fixture.csv")
    state.reservations = load_reservations(FIXTURES_DIR / "tickets_fixture.csv")
    state.host_messages = []
    state.classifications = {}
    state.routing_decisions = {}
    state.uplift_ledger = []
    state.host_contact_records = []
    state.offers = set()
    yield


@pytest.fixture
def mcp_app():
    return mcp


@pytest.fixture
def call_tool():
    """Calls a derived tool's underlying function directly (bypassing the
    Tool Runner / API) and parses its JSON-string return value back into a
    dict for test assertions.

    Every derived tool returns a JSON string, not a dict, because that's
    the only shape `@beta_tool`/`@beta_async_tool` actually accept
    (`stranded_guest_helper.agents._tool_result.as_tool_result`) -- a
    plain dict is silently misinterpreted as an iterable of content
    blocks by the SDK and rejected by the API.
    """

    async def _call(tool, **kwargs):
        return json.loads(await tool.func(**kwargs))

    return _call


@pytest.fixture
def stub_catalog(monkeypatch):
    """A synthetic booking-tool catalog plus a fully-populated derived-tool
    registry, for tests of the allowlist mechanism itself.
    """
    monkeypatch.setattr(allowlists, "DERIVED_TOOL_REGISTRY", {})
    for name in ALL_DERIVED_TOOL_NAMES:
        allowlists.register_derived_tool(name, SimpleNamespace(name=name))
    return {name: SimpleNamespace(name=name) for name in ALL_BOOKING_TOOL_NAMES}
