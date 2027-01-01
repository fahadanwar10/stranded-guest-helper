"""Unit tests for run_batch_and_write_report()'s write behavior: survives a
partial run (spec FR-008) and always overwrites, never merges (spec FR-009).
No real API calls -- the batch call itself is stubbed to raise or to do
nothing, so only the write behavior is under test.
"""

from pathlib import Path

import pytest

from stranded_guest_helper.report import run_batch_and_write_report


async def test_report_is_written_even_if_the_batch_call_raises(tmp_path, monkeypatch):
    output_path = tmp_path / "ticket-run-report.md"

    async def raising_dispatch(**kwargs):
        raise RuntimeError("simulated OpenRouter failure partway through the batch")

    monkeypatch.setattr(
        "stranded_guest_helper.report.dispatch_triage_for_all", raising_dispatch
    )

    with pytest.raises(RuntimeError):
        await run_batch_and_write_report(output_path)

    assert output_path.is_file()
    assert "Ticket Run Report" in output_path.read_text()


async def test_a_second_run_overwrites_rather_than_merges(tmp_path, monkeypatch):
    output_path = tmp_path / "ticket-run-report.md"
    output_path.write_text("stale content from an earlier run that must not survive")

    async def noop_dispatch(**kwargs):
        pass

    monkeypatch.setattr("stranded_guest_helper.report.dispatch_triage_for_all", noop_dispatch)

    await run_batch_and_write_report(output_path)

    content = output_path.read_text()
    assert "stale content from an earlier run" not in content
    assert "Ticket Run Report" in content
