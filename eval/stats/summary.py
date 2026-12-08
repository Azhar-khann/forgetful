"""Summarises one run: accuracy, evidence found, memory size and reader tokens (task 1.6).

Prints the summary and writes it as markdown, by default next to the results file:
plain.jsonl gives plain-summary.md.

Usage:
  .venv/bin/python -m eval.stats.summary <results file> <eval-results file> <data file>
      [--out <file>]
"""

import argparse
from pathlib import Path

from eval.stats.common import (
    KINDS,
    Verdicts,
    accuracy,
    best_evidence_position,
    is_unanswerable,
    load_answer_key,
    load_results,
    load_verdicts,
    share,
    table,
)

TOKEN_COUNTS = {
    "input_tokens": "Input",
    "cached_tokens": "of which cached",
    "cache_write_tokens": "of which cache writes",
    "output_tokens": "Output",
    "reasoning_tokens": "of which reasoning",
}


def evidence_found(results: dict[str, dict], key: dict[str, dict]) -> dict[str, list[bool]]:
    """For each kind, whether each answerable question had a note from an evidence chat
    among the notes returned (spec section 12.3)."""
    found = {kind: [] for kind in KINDS}
    for question_id, line in results.items():
        if not is_unanswerable(question_id):
            raw = key[question_id]
            found[raw["question_type"]].append(best_evidence_position(line, raw) is not None)
    return found


def summarise(name: str, results: dict[str, dict], verdicts: Verdicts, key: dict) -> str:
    lines = list(results.values())
    versions = ", ".join(sorted({line["version"] for line in lines}))

    scores = accuracy(verdicts.correct, key)
    accuracy_rows = [[kind, count, value] for kind, (value, count) in scores.per_kind.items()]
    accuracy_rows += [
        ["**Task-averaged**", "", scores.task_averaged],
        ["**Overall**", scores.overall[1], scores.overall[0]],
        ["**Abstention** (unanswerable questions)", scores.abstention[1], scores.abstention[0]],
    ]

    found = evidence_found(results, key)
    found_rows = [[kind, len(v), sum(v), share(v)] for kind, v in found.items()]
    everything = [value for values in found.values() for value in values]
    found_rows.append(["**Overall**", len(everything), sum(everything), share(everything)])

    sizes = {
        "Chats per question": [len(line["sessions"]) for line in lines],
        "Notes per question": [sum(s["notes_created"] for s in line["sessions"]) for line in lines],
    }
    size_rows = [
        [label, f"{sum(values) / len(values):.1f}", min(values), max(values)]
        for label, values in sizes.items()
    ]

    token_rows = []
    for field, label in TOKEN_COUNTS.items():
        total = sum(line["reader"][field] for line in lines)
        token_rows.append([label, f"{total:,}", f"{total / len(lines):,.1f}"])

    return f"""\
# Summary of {name}

- Version: {versions}
- Questions: {len(lines)}
- Judge: {verdicts.judge}

## Accuracy

Computed as in LongMemEval's `print_qa_metrics.py`. Task-averaged is the mean of the six
kinds. The unanswerable questions also count in their own kind.

{table(["Kind", "Questions", "Accuracy"], accuracy_rows)}

## Evidence found

The share of answerable questions where at least one returned note came from an evidence
chat (spec section 12.3).

{table(["Kind", "Answerable questions", "Evidence found", "Share"], found_rows)}

## Size of the memories

{table(["", "Mean", "Lowest", "Highest"], size_rows)}

## Reader tokens

{table(["", "Total", "Per question"], token_rows)}
"""


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.summary")
    parser.add_argument("results", type=Path)
    parser.add_argument("eval_results", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    results = load_results(args.results)
    verdicts = load_verdicts(args.eval_results, results)
    key = load_answer_key(args.data, results)
    text = summarise(str(args.results), results, verdicts, key)
    out = args.out or args.results.with_name(f"{args.results.stem}-summary.md")
    out.write_text(text, encoding="utf-8")
    print(text)
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
