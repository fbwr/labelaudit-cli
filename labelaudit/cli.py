"""Command line entry point for labelaudit."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import RecordError, build_report, format_text, iter_jsonl, report_as_dict
from .store import SqliteStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="labelaudit",
        description="Audit JSONL labels for rare classes and conflicting duplicates.",
    )
    parser.add_argument("input", type=Path, help="JSONL file with text and label fields")
    parser.add_argument("--min-count", type=int, default=20, help="rare label threshold")
    parser.add_argument("--db", default=":memory:", help="SQLite file for audit tables")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--limit", type=int, default=10, help="rows shown per section")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.min_count < 1:
        parser.error("--min-count must be at least 1")
    if args.limit < 1:
        parser.error("--limit must be at least 1")
    if not args.input.is_file():
        print(f"error: input not found: {args.input}", file=sys.stderr)
        return 2
    store = SqliteStore(args.db)
    try:
        store.reset()
        try:
            store.add_many(iter_jsonl(args.input))
        except RecordError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        report = build_report(args.input, store, args.min_count)
    finally:
        store.close()
    if args.json:
        print(json.dumps(report_as_dict(report), indent=2))
    else:
        print(format_text(report, args.limit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
