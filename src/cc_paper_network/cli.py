"""Command-line entry point for cc-paper-network."""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .inspire import InspireClient, InspireError
from .network import BuildOptions, build_network, write_vault
from .vault import safe_filename


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cc-paper-network",
        description=(
            "Build an Obsidian vault of HEP papers around a seed paper, "
            "using its InspireHEP citekey."
        ),
    )
    p.add_argument("citekey", help="InspireHEP citekey of the seed paper, e.g. 'Maldacena:1997re'")
    p.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Parent directory in which to create the vault (default: current dir).",
    )
    p.add_argument(
        "--max-citers",
        type=int,
        default=50,
        help="Maximum number of citing papers to fetch (default: 50).",
    )
    p.add_argument(
        "--max-refs-per-citer",
        type=int,
        default=100,
        help="Maximum references per citing paper to fetch (default: 100).",
    )
    p.add_argument(
        "--all",
        action="store_true",
        help="Fetch all citing papers and all their references (overrides --max-citers and --max-refs-per-citer).",
    )
    p.add_argument(
        "--no-citer-refs",
        action="store_true",
        help="Do not fetch references of citing papers (R(C0)).",
    )
    p.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing markdown files in the vault.",
    )
    p.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="Increase log verbosity (-v: info, -vv: debug).",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    level = logging.WARNING
    if args.verbose >= 2:
        level = logging.DEBUG
    elif args.verbose == 1:
        level = logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")

    parent = (args.output or Path.cwd()).resolve()
    parent.mkdir(parents=True, exist_ok=True)
    vault_dir = parent / safe_filename(args.citekey)

    client = InspireClient()
    max_citers = sys.maxsize if args.all else args.max_citers
    max_refs = sys.maxsize if args.all else args.max_refs_per_citer
    opts = BuildOptions(
        max_citers=max_citers,
        max_refs_per_citer=max_refs,
        fetch_citer_refs=not args.no_citer_refs,
        overwrite=args.overwrite,
    )

    try:
        result = build_network(args.citekey, client, opts)
    except InspireError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    n = write_vault(result, vault_dir, overwrite=args.overwrite)
    print(f"Wrote {n} papers to {vault_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
