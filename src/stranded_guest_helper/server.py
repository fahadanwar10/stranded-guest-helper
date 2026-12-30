"""FastMCP server exposing the six booking tools.

At start-up, loads both source CSVs into the shared in-memory `state` before
any tool call is served (spec.md FR-003; quickstart.md "Run the server").
Tool modules register themselves onto `mcp` via the `@mcp.tool` decorator and
are imported below, once each exists, purely for that registration side
effect.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastmcp import FastMCP

from stranded_guest_helper.data_loader import DataLoadError, load_listings, load_reservations
from stranded_guest_helper.state import State

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
LISTINGS_FILENAME = "airbnb_lisbon_open_listings_2026-11-16.csv"
TICKETS_FILENAME = "airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv"

mcp = FastMCP("stranded-guest-helper")
state = State()


def load_state(data_dir: Path | None = None) -> None:
    """Populate `state` from the two source CSVs.

    Exits the process with a clear error if either file is missing or fails
    to parse — the server must never start serving with a partially-loaded
    store (spec.md Edge Cases).
    """
    resolved_dir = data_dir or Path(
        os.environ.get("STRANDED_GUEST_HELPER_DATA_DIR", DEFAULT_DATA_DIR)
    )
    try:
        listings = load_listings(resolved_dir / LISTINGS_FILENAME)
        reservations = load_reservations(resolved_dir / TICKETS_FILENAME)
    except DataLoadError as exc:
        print(f"Failed to load startup data: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    state.listings = listings
    state.reservations = reservations


# Import tool modules below for their @mcp.tool registration side effects.
# Each import must come after `mcp` and `state` are defined above, since the
# tool modules import them back from this module.
from stranded_guest_helper.tools import search_open_listings, hold_booking  # noqa: E402,F401
from stranded_guest_helper.tools import issue_refund  # noqa: E402,F401
from stranded_guest_helper.tools import handoff_to_safety_agent  # noqa: E402,F401
from stranded_guest_helper.tools import lookup_reservation, message_host  # noqa: E402,F401

if __name__ == "__main__":
    load_state()
    mcp.run()
