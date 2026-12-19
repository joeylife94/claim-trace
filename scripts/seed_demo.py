"""Idempotent, non-destructive demo corpus seeding CLI (V1-DEMO).

Delegates directly to :mod:`claimtrace_api.demo.seeder` so local runs, Docker
containers, and CI tests share one canonical implementation.

Usage (Docker Compose, recommended):
    make seed-demo

Usage (host virtualenv):
    cd apps/api && uv run python ../../scripts/seed_demo.py

Replacing synthetic demo patents with real KIPRIS public patent PDFs:
    Place your text-based Korean patent PDFs in a directory (e.g. ./kipris_pdfs),
    run this script with ``--pdf-dir``, and configure ``DEMO_ALLOWED_DOCUMENT_IDS``
    with the resulting document UUIDs printed below.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from claimtrace_api.demo.seeder import seed_demo


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Idempotently seed ClaimTrace with demo Korean patent PDFs (non-destructive)."
    )
    parser.add_argument(
        "--pdf-dir",
        type=Path,
        default=None,
        help=(
            "Optional directory of real KIPRIS text-based PDFs to seed "
            "instead of synthetic samples."
        ),
    )
    args = parser.parse_args(argv)
    return asyncio.run(seed_demo(pdf_dir=args.pdf_dir))


if __name__ == "__main__":
    sys.exit(main())
