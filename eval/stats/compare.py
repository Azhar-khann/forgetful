"""Compares two runs on the same questions, verdict by verdict (task 1.10).

Usage:
  .venv/bin/python -m eval.stats.compare <first results> <first eval-results>
      <second results> <second eval-results> <data file> --out <file>
"""

import argparse
from dataclasses import dataclass
from pathlib import Path

from eval.stats.answers import in_list
from eval.stats.common import (
    KINDS,
    Verdicts,
    accuracy,
    is_unanswerable,
    load_answer_key,
    load_results,
    load_verdicts,
    table,
)

# What can happen to a verdict: (right in the first run, right in the second).
CHANGES = {
    (True, True): "stayed right",
    (False, False): "stayed wrong",
    (True, False): "right to wrong",
    (False, True): "wrong to right",
}


@dataclass(frozen=True)
class Run:
    name: str
    results: dict[str, dict]
    verdicts: Verdicts


def changes(first: Run, second: Run) -> dict[str, str]:
    """What happened to each question's verdict, by question id."""
    if first.results.keys() != second.results.keys():
        raise ValueError("the two runs do not hold the same questions")
    if first.verdicts.judge != second.verdicts.judge:
        raise ValueError("the two runs were judged by different models")
    after = second.verdicts.correct
    return {i: CHANGES[before, after[i]] for i, before in first.verdicts.correct.items()}


def identical_answers(first: Run, second: Run) -> int:
    """How many answers are the same, character for character."""
    return sum(
        line["hypothesis"] == second.results[question_id]["hypothesis"]
        for question_id, line in first.results.items()
    )


def groups(ids: list[str], key: dict[str, dict]) -> dict[str, list[str]]:
    """The question ids of each row in the tables."""
    rows = {kind: [i for i in ids if key[i]["question_type"] == kind] for kind in KINDS}
    rows["**Overall**"] = ids
    rows["**Unanswerable questions**"] = [i for i in ids if is_unanswerable(i)]
    return rows


def accuracy_table(first: Run, second: Run, key: dict[str, dict]) -> str:
    one, two = (accuracy(run.verdicts.correct, key) for run in (first, second))
    rows = [[kind, count, value, two.per_kind[kind][0]]
            for kind, (value, count) in one.per_kind.items()]
    rows += [
        ["**Overall**", one.overall[1], one.overall[0], two.overall[0]],
        ["**Unanswerable questions**", one.abstention[1], one.abstention[0], two.abstention[0]],
    ]
    return table(["Kind", "Questions", "First", "Second"], rows)


def changes_table(changed: dict[str, str], key: dict[str, dict]) -> str:
    rows = []
    for label, ids in groups(list(changed), key).items():
        counts = [sum(changed[i] == change for i in ids) for change in CHANGES.values()]
        rows.append([label, len(ids), *counts])
    headings = [change.capitalize() for change in CHANGES.values()]
    return table(["Kind", "Questions", *headings], rows)


def changed_list(first: Run, second: Run, changed: dict[str, str], key: dict[str, dict]) -> str:
    parts = []
    for kind in KINDS:
        for question_id in sorted(changed):
            raw = key[question_id]
            if raw["question_type"] != kind or changed[question_id].startswith("stayed"):
                continue
            note = ", unanswerable" if is_unanswerable(question_id) else ""
            parts.append(f"""\
### {question_id} ({kind}{note}): {changed[question_id]}

- **Question:** {in_list(raw["question"])}
- **Correct answer:** {in_list(raw["answer"])}
- **First answer:** {in_list(first.results[question_id]["hypothesis"])}
- **Second answer:** {in_list(second.results[question_id]["hypothesis"])}
""")
    return "\n".join(parts) or "None.\n"


def compare(first: Run, second: Run, key: dict[str, dict]) -> str:
    changed = changes(first, second)
    return f"""\
# {first.name} against {second.name}

- First: {first.name}
- Second: {second.name}
- Judge of both: {first.verdicts.judge}
- Identical answers, character for character: {identical_answers(first, second)} of \
{len(changed)}
- Verdicts that changed: {sum(not c.startswith("stayed") for c in changed.values())} of \
{len(changed)}

## Accuracy

The unanswerable questions also count in their own kind.

{accuracy_table(first, second, key)}

## What happened to each verdict

{changes_table(changed, key)}

## Every question whose verdict changed

{changed_list(first, second, changed, key)}"""


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.compare")
    for name in ("first", "first_eval_results", "second", "second_eval_results", "data"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    runs = []
    for path, judged in [(args.first, args.first_eval_results),
                         (args.second, args.second_eval_results)]:
        results = load_results(path)
        runs.append(Run(str(path), results, load_verdicts(judged, results)))
    first, second = runs
    text = compare(first, second, load_answer_key(args.data, first.results))
    args.out.write_text(text, encoding="utf-8")
    print(text)
    print(f"Written to {args.out}")


if __name__ == "__main__":
    main()
