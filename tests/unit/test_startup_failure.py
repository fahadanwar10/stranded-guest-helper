"""Unit test for the server's startup failure path.

See spec.md Edge Cases: the server must never start serving with a
partially-loaded store.
"""

from pathlib import Path

import pytest

from stranded_guest_helper.server import load_state


def test_exits_with_clear_error_when_data_dir_is_empty(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc_info:
        load_state(tmp_path)

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Open listings export not found" in captured.err


def test_exits_with_clear_error_on_malformed_csv(tmp_path, capsys):
    listings_path = tmp_path / "airbnb_lisbon_open_listings_2026-11-16.csv"
    listings_path.write_text("listing_id,available_from\nLST-1,not-a-date\n")
    tickets_path = tmp_path / "airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv"
    tickets_path.write_text("ticket_id\nLIS-TKT-0001\n")

    with pytest.raises(SystemExit) as exc_info:
        load_state(tmp_path)

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Failed to load startup data" in captured.err


def test_succeeds_with_well_formed_fixtures():
    fixtures_dir = Path(__file__).parent.parent / "fixtures"
    # Reuse the fixture CSVs under their production filenames via a temp
    # symlink-free copy is unnecessary here: load_state takes a directory and
    # the fixed production filenames, so point it at a directory that has
    # them under those exact names.
    import shutil
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        shutil.copy(
            fixtures_dir / "listings_fixture.csv",
            tmp_dir / "airbnb_lisbon_open_listings_2026-11-16.csv",
        )
        shutil.copy(
            fixtures_dir / "tickets_fixture.csv",
            tmp_dir / "airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv",
        )
        load_state(tmp_dir)  # must not raise
