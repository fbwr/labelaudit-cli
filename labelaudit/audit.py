"""Core JSONL parsing and report formatting for labelaudit."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

_WHITESPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class Record:
    text_key: str
    raw_text: str
    label: str


class RecordError(ValueError):
    """Raised when a JSONL row cannot be audited."""


def normalize_text(text: str) -> str:
    return _WHITESPACE.sub(" ", text.strip()).lower()


def parse_record(payload: object, line_no: int) -> Record:
    if not isinstance(payload, dict):
        raise RecordError(f"line {line_no}: expected a JSON object")
    text = payload.get("text")
    label = payload.get("label")
    if not isinstance(text, str) or not text.strip():
        raise RecordError(f"line {line_no}: text must be a non-empty string")
    if not isinstance(label, str) or not label.strip():
        raise RecordError(f"line {line_no}: label must be a non-empty string")
    raw_text = text.strip()
    return Record(normalize_text(raw_text), raw_text, label.strip())


def iter_jsonl(path: Path) -> Iterator[Record]:
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise RecordError(f"line {line_no}: invalid JSON: {exc.msg}") from exc
            yield parse_record(payload, line_no)


@dataclass(frozen=True)
class Finding:
    text_key: str
    labels: tuple[str, ...]
    count: int


@dataclass(frozen=True)
class Report:
    input_path: str
    records: int
    labels: tuple[tuple[str, int], ...]
    rare: tuple[tuple[str, int], ...]
    conflicts: tuple[Finding, ...]
    min_count: int


def build_report(input_path: Path, store, min_count: int) -> Report:
    return Report(
        input_path=str(input_path),
        records=store.record_count(),
        labels=tuple(store.label_counts()),
        rare=tuple(store.rare_labels(min_count)),
        conflicts=tuple(
            Finding(row[0], tuple(row[1].split("\x1f")), row[2])
            for row in store.conflicts()
        ),
        min_count=min_count,
    )


def format_text(report: Report, limit: int = 10) -> str:
    lines = [
        f"Label audit: {report.input_path}",
        f"Records: {report.records}",
        f"Labels: {len(report.labels)}",
    ]
    if report.rare:
        lines.append(f"Rare labels (count < {report.min_count}):")
        for label, count in report.rare[:limit]:
            lines.append(f"  - {label}: {count}")
    else:
        lines.append("Rare labels: none")
    if report.conflicts:
        lines.append(f"Conflicting duplicates: {len(report.conflicts)}")
        for finding in report.conflicts[:limit]:
            joined = ", ".join(finding.labels)
            lines.append(f"  - {finding.text_key!r} -> {joined} ({finding.count} rows)")
    else:
        lines.append("Conflicting duplicates: none")
    return "\n".join(lines)


def report_as_dict(report: Report) -> dict:
    return {
        "input": report.input_path,
        "records": report.records,
        "min_count": report.min_count,
        "labels": dict(report.labels),
        "rare": dict(report.rare),
        "conflicts": [
            {"text_key": f.text_key, "labels": list(f.labels), "count": f.count}
            for f in report.conflicts
        ],
    }
