"""Writes every question with its answer, for reading by hand (task 1.6).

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
    best_evidence_position,
    evidence_chats,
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
    chats = "; ".join(
        f"{chat['label']}, `{chat['session_id']}`, notes created: {chat['notes_created']}"
        for chat in evidence_chats(line, raw)
    )
    position = best_evidence_position(line, raw)
    if position is None:
        returned = f"no, none of the {len(line['retrieved'])} notes returned"
    else:
        returned = f"yes, best position {position} of {len(line['retrieved'])}"
    return f"""\
### {question_id}: {verdict}

- **Question:** {in_list(raw["question"])}
- **Question date:** {line["question_date"]}
- **Correct answer:** {in_list(raw["answer"])}
- **Our answer:** {in_list(line["hypothesis"])}
- **Verdict of {verdicts.judge}:** {verdict}
- **Evidence chats:** {chats or "none"}
- **Note from an evidence chat returned:** {returned}
"""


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
