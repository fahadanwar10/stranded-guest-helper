#!/usr/bin/env python3
"""Run all 60 tickets through the ticket-handling agents (via OpenRouter)
and save the results report. See specs/003-ticket-run-report/quickstart.md.

Usage:
    uv run --env-file .env python scripts/run_ticket_report.py
"""

import asyncio

from stranded_guest_helper.report import run_batch_and_write_report
from stranded_guest_helper.server import load_state


def main() -> None:
    load_state()
    asyncio.run(run_batch_and_write_report())
    print("Wrote reports/ticket-run-report.md")


if __name__ == "__main__":
    main()
