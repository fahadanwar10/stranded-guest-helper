"""Contract test for the agent allowlist mechanism. See contracts/agent-allowlists.md.

Exercises build_tools_for against a synthetic catalog of stub tools (the
`stub_catalog` fixture), not the real derived-tool implementations -- the
guarantee being tested is the filtering mechanism itself (spec SC-003),
independent of whether every real derived tool has been implemented yet by
another story.
"""

import pytest

from stranded_guest_helper.agents import allowlists
from stranded_guest_helper.models import AgentRole


@pytest.mark.parametrize("role", list(AgentRole))
def test_build_tools_for_matches_the_documented_allowlist_exactly(stub_catalog, role):
    tools = allowlists.build_tools_for(role, stub_catalog)
    built_names = {t.name for t in tools}
    row = allowlists.ALLOWLIST[role]
    assert built_names == row["booking"] | row["derived"]
