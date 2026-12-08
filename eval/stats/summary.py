"""Summarises one run: accuracy, evidence found, extraction coverage, memory size and tokens
(tasks 1.6, 1.7 and 1.9). What does not apply to a reference point is left out.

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
    has_notes,
    has_search,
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


def accuracy_section(verdicts: Verdicts, key: dict[str, dict]) -> str:
    scores = accuracy(verdicts.correct, key)
    rows = [[kind, count, value] for kind, (value, count) in scores.per_kind.items()]
    rows += [
        ["**Task-averaged**", "", scores.task_averaged],
        ["**Overall**", scores.overall[1], scores.overall[0]],
        ["**Abstention** (unanswerable questions)", scores.abstention[1], scores.abstention[0]],
    ]
    return f"""\
## Accuracy

Computed as in LongMemEval's `print_qa_metrics.py`. Task-averaged is the mean of the six
kinds. The unanswerable questions also count in their own kind.

{table(["Kind", "Questions", "Accuracy"], rows)}
"""


def evidence_section(results: dict[str, dict], key: dict[str, dict]) -> str:
    found = evidence_found(results, key)
    rows = [found_row(kind, values) for kind, values in found.items()]
    rows.append(found_row("**Overall**", [f for values in found.values() for f in values]))
    return f"""\
## Evidence found

For the answerable questions: the share, and in brackets the number, where

- by message: at least one returned note came from an evidence message
- every session: for each evidence session that has evidence messages, at least one returned
  note came from one of them
- by session: at least one returned note came from an evidence session (the old measure)

{table(["Kind", "Questions", "By message", "Every session", "By session"], rows)}
"""


def chat_evidence_section(results: dict[str, dict], key: dict[str, dict]) -> str:
    """For raw-search, which returns whole chats."""
    found = {kind: [] for kind in KINDS}
    for question_id, line in results.items():
        if not is_unanswerable(question_id):
            raw = key[question_id]
            found[raw["question_type"]].append(best_chat_position(line, raw) is not None)
    found["**Overall**"] = [value for values in found.values() for value in values]
    rows = [[label, len(v), f"{share(v)} ({sum(v)})"] for label, v in found.items()]
    return f"""\
## Evidence found

For the answerable questions: the share, and in brackets the number, where at least one
returned chat is an evidence session.

{table(["Kind", "Questions", "By session"], rows)}
"""


def coverage_section(results: dict[str, dict], key: dict[str, dict]) -> str:
    evidence = evidence_of_answerable(results, key)
    messages = [message for values in evidence.values() for message in values]
    rows = [coverage_row(kind, values) for kind, values in evidence.items()]
    rows.append(coverage_row("**Overall**", messages))
    for role in ("user", "assistant"):
        rows.append(coverage_row(f"From the {role}", [m for m in messages if m.role == role]))
    return f"""\
## Extraction coverage

Of the evidence messages of the answerable questions, how many produced at least one note.

{table(["", "Evidence messages", "Produced a note", "Share"], rows)}
"""


def size_section(lines: list[dict]) -> str:
    sizes = {"Chats per question": [len(line["sessions"]) for line in lines]}
    title = "Size of the histories"
    if all(has_notes(line) for line in lines):
        title = "Size of the memories"
        sizes["Notes per question"] = [
            sum(chat["notes_created"] for chat in line["sessions"]) for line in lines
        ]
    rows = [
        [label, f"{sum(values) / len(values):.1f}", min(values), max(values)]
        for label, values in sizes.items()
    ]
    return f"## {title}\n\n{table(['', 'Mean', 'Lowest', 'Highest'], rows)}\n"


def token_section(title: str, counts: dict[str, list[int]]) -> str:
    rows = [
        [label, f"{sum(values):,}", f"{sum(values) / len(values):,.1f}"]
        for label, values in counts.items()
    ]
    return f"## {title}\n\n{table(['', 'Total', 'Per question'], rows)}\n"


def summarise(name: str, results: dict[str, dict], verdicts: Verdicts, key: dict) -> str:
    lines = list(results.values())
    versions = ", ".join(sorted({line["version"] for line in lines}))
    sections = [
        f"""\
# Summary of {name}

- Version: {versions}
- Questions: {len(lines)}
- Judge: {verdicts.judge}
""",
        accuracy_section(verdicts, key),
    ]
    if all(has_notes(line) for line in lines):
        sections += [evidence_section(results, key), coverage_section(results, key)]
    elif all(has_search(line) for line in lines):
        sections.append(chat_evidence_section(results, key))
    sections.append(size_section(lines))
    reader_counts = {
        label: [line["reader"][field] for line in lines] for field, label in TOKEN_COUNTS.items()
    }
    sections.append(token_section("Reader tokens", reader_counts))
    if all("embedding" in line for line in lines):
        embedded = {"Input": [line["embedding"]["input_tokens"] for line in lines]}
        sections.append(token_section("Embedding tokens", embedded))
    return "\n".join(sections)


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
