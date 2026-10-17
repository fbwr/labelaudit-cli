# labelaudit-cli

Audit JSONL classification labels before training. `labelaudit` reports classes below a count threshold and normalized text strings that appear under more than one label.

## Quick start

```sh
python -m labelaudit train.jsonl --min-count 20
```

Use `--db audit.sqlite` to keep the audit tables for follow-up SQL queries.

## Flags

| Flag | Default | Purpose |
| --- | --- | --- |
| `input` | required | JSONL file with `text` and `label` fields. |
| `--min-count` | `20` | Labels with fewer rows are reported as rare. |
| `--db` | `:memory:` | SQLite file used for the temporary audit store. |
| `--json` | off | Print the report as JSON instead of text. |
| `--limit` | `10` | Maximum rare labels and conflicts printed per section. |

## Input

Each non-empty line must be a JSON object:

```json
{"text": "Reset my password", "label": "account"}
{"text": "reset   my password", "label": "billing"}
```

Text is trimmed, lowercased, and whitespace-collapsed before duplicate checks. The original text is retained in SQLite for inspection.

## Sample output

```text
Label audit: train.jsonl
Records: 42
Labels: 3
Rare labels (count < 20):
  - widget: 4
Conflicting duplicates: 1
  - 'reset my password' -> account, billing (2 rows)
```

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Audit completed, including reports with findings. |
| `2` | Invalid arguments, unreadable input, or malformed JSONL. |

## Tests

```sh
python -m unittest discover -s tests -v
```
