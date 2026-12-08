"""Writes every question with its answer, for reading by hand (tasks 1.6, 1.7 and
1.9). What does not apply to a reference point is left out.

Grouped by kind, wrong answers first within each kind. By default the file is written
next to the results file: plain.jsonl gives plain-answers.md.

Usage:
  .venv/bin/python -m eval.stats.answers <results file> <eval-results file> <data file>
      [--out <file>]
"""

import argparse
from pathlib import Path

from eval.stats.common import (
    KINDS,
    Verdicts,
    best_chat_position,
    best_message_position,
    evidence_chats,
    evidence_messages,
    has_notes,
    has_search,
    load_answer_key,
    load_results,
    load_verdicts,
)


def in_list(value) -> str:
    """Text that stays inside its list item, even when it has several lines."""
    return "\n  ".join(str(value).splitlines())


def describe(line: dict, raw: dict, verdicts: Verdicts) -> str:
    question_id = line["question_id"]
    verdict = "correct" if verdicts.correct[question_id] else "wrong"
    parts = [
        f"""\
### {question_id}: {verdict}

- **Question:** {in_list(raw["question"])}
- **Question date:** {line["question_date"]}
- **Correct answer:** {in_list(raw["answer"])}
- **Our answer:** {in_list(line["hypothesis"])}
- **Verdict of {verdicts.judge}:** {verdict}
"""
    ]
    chats = [
        f"{chat['label']}, `{chat['session_id']}`"
        + (f", notes created: {chat['notes_created']}" if has_notes(line) else "")
        for chat in evidence_chats(line, raw)
    ]
    parts.append(f"- **Evidence chats:** {'; '.join(chats) or 'none'}\n")
    if has_notes(line):
        messages = [
            f"{message.id}, {message.role}, {'produced a note' if message.has_note else 'no note'}"
            for message in evidence_messages(line, raw)
        ]
        by_chat = returned(best_chat_position(line, raw), len(line["retrieved"]), "notes")
        by_message = returned(best_message_position(line, raw), len(line["retrieved"]), "notes")
        parts += [
            f"- **Note from an evidence chat returned:** {by_chat}\n",
            f"- **Evidence messages:** {'; '.join(messages) or 'none'}\n",
            f"- **Note from an evidence message returned:** {by_message}\n",
        ]
    elif has_search(line):
        by_chat = returned(best_chat_position(line, raw), len(line["retrieved"]), "chats")
        parts.append(f"- **Evidence chat returned:** {by_chat}\n")
    return "".join(parts)


def returned(position: int | None, count: int, what: str) -> str:
    if position is None:
        return f"no, none of the {count} {what} returned"
    return f"yes, best position {position} of {count}"


def list_answers(name: str, results: dict[str, dict], verdicts: Verdicts, key: dict) -> str:
    parts = [f"# Answers in {name}\n"]
    for kind in KINDS:
        ids = [question_id for question_id in results if key[question_id]["question_type"] == kind]
        if not ids:
            continue
        # Wrong answers first, then by id.
        ids.sort(key=lambda question_id: (verdicts.correct[question_id], question_id))
        wrong = sum(not verdicts.correct[question_id] for question_id in ids)
        parts.append(f"## {kind}: {wrong} wrong of {len(ids)}\n")
        parts += [describe(results[i], key[i], verdicts) for i in ids]
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.answers")
    parser.add_argument("results", type=Path)
    parser.add_argument("eval_results", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    results = load_results(args.results)
    verdicts = load_verdicts(args.eval_results, results)
    key = load_answer_key(args.data, results)
    out = args.out or args.results.with_name(f"{args.results.stem}-answers.md")
    out.write_text(list_answers(str(args.results), results, verdicts, key), encoding="utf-8")
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
