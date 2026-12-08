"""Summarises one run: accuracy, evidence found, extraction coverage, memory size and reader
tokens (tasks 1.6 and 1.9).

Prints the summary and writes it as markdown, by default next to the results file:
plain.jsonl gives plain-summary.md.

Usage:
  .venv/bin/python -m eval.stats.summary <results file> <eval-results file> <data file>
      [--out <file>]
"""

import argparse
from dataclasses import dataclass
from pathlib import Path

from eval.stats.common import (
    KINDS,
    EvidenceMessage,
    Verdicts,
    accuracy,
    best_chat_position,
    best_message_position,
    every_session_found,
    evidence_messages,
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


@dataclass(frozen=True)
class Found:
    """Whether one question's evidence was among the notes returned (spec section 12.3)."""

    by_message: bool
    every_session: bool
    by_session: bool


def evidence_found(results: dict[str, dict], key: dict[str, dict]) -> dict[str, list[Found]]:
    """For each kind, what was found for each answerable question."""
    found = {kind: [] for kind in KINDS}
    for question_id, line in results.items():
        if not is_unanswerable(question_id):
            raw = key[question_id]
            found[raw["question_type"]].append(
                Found(
                    by_message=best_message_position(line, raw) is not None,
                    every_session=every_session_found(line, raw),
                    by_session=best_chat_position(line, raw) is not None,
                )
            )
    return found


def found_row(label: str, found: list[Found]) -> list:
    measures = ([f.by_message for f in found], [f.every_session for f in found],
                [f.by_session for f in found])
    return [label, len(found), *(f"{share(values)} ({sum(values)})" for values in measures)]


def evidence_of_answerable(
    results: dict[str, dict], key: dict[str, dict]
) -> dict[str, list[EvidenceMessage]]:
    """For each kind, the evidence messages of its answerable questions."""
    messages = {kind: [] for kind in KINDS}
    for question_id, line in results.items():
        if not is_unanswerable(question_id):
            raw = key[question_id]
            messages[raw["question_type"]] += evidence_messages(line, raw)
    return messages


def coverage_row(label: str, messages: list[EvidenceMessage]) -> list:
    with_note = [message.has_note for message in messages]
    return [label, len(with_note), sum(with_note), share(with_note)]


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
    found_rows = [found_row(kind, values) for kind, values in found.items()]
    found_rows.append(found_row("**Overall**", [f for values in found.values() for f in values]))

    evidence = evidence_of_answerable(results, key)
    messages = [message for values in evidence.values() for message in values]
    coverage_rows = [coverage_row(kind, values) for kind, values in evidence.items()]
    coverage_rows.append(coverage_row("**Overall**", messages))
    for role in ("user", "assistant"):
        coverage_rows.append(
            coverage_row(f"From the {role}", [m for m in messages if m.role == role])
        )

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

For the answerable questions: the share, and in brackets the number, where

- by message: at least one returned note came from an evidence message
- every session: for each evidence session that has evidence messages, at least one returned
  note came from one of them
- by session: at least one returned note came from an evidence session (the old measure)

{table(["Kind", "Questions", "By message", "Every session", "By session"], found_rows)}

## Extraction coverage

Of the evidence messages of the answerable questions, how many produced at least one note.

{table(["", "Evidence messages", "Produced a note", "Share"], coverage_rows)}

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
