"""Shapes a derived tool's dict payload into what the Anthropic SDK's
`@beta_tool`/`@beta_async_tool` decorators actually accept as a return
value.

`BetaFunctionToolResultType` (anthropic.lib.tools._beta_functions) is
`Union[str, Iterable[BetaContent]]` -- a plain `dict` return value is
accepted at import time (dicts are iterable) but silently misinterpreted:
the SDK iterates it and gets back its *keys* as bare strings, which the
API then rejects as invalid tool_result content ("Input should be an
object"). A JSON-encoded string takes the documented `str` branch instead,
exactly like 001-booking-tools-mcp-server's booking tools already do via
`anthropic.lib.tools.mcp.async_mcp_tool`.
"""

from __future__ import annotations

import json
from typing import Any


def as_tool_result(data: dict[str, Any]) -> str:
    return json.dumps(data)
