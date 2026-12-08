"""Compares the Luna and Sol judges with GPT-4o, the official judge (task 1.8).

Reads the three eval-results files that evaluate_qa.py wrote next to the results file. It
reports numbers only: which judge is used is decided by hand (spec section 12.5).

Usage:
  .venv/bin/python -m eval.stats.bridge_check <results file> <data file> --out <file>
"""

import argparse
from collections import Counter
from pathlib import Path

from eval.stats.answers import in_list
from eval.stats.common import (
    KINDS,
    Accuracy,
    Verdicts,
    accuracy,
    is_unanswerable,
    load_answer_key,
    load_results,
    load_verdicts,
    table,
)

# Spec section 12.5, word for word.
RULE = (
    "**Bridge check, before 14 January 2027:** judge the development answers with the official "
    "judge and with `gpt-6-luna`. Luna becomes the judge if three things hold: it gives the same "
    "yes or no on at least 95% of them, every disagreement has been read by hand, and the "
    "disagreements do not pile up in one kind of question. Otherwise the judge is `gpt-6.2-sol`."
)

OFFICIAL = "GPT-4o"
# Each judge's name here, and the name evaluate_qa.py puts in its file name.
JUDGES = {OFFICIAL: "gpt-4o", "Luna": "gpt-6-luna", "Sol": "gpt-6.2-sol"}


def disagreements(official: Verdicts, other: Verdicts) -> list[str]:
    """The ids of the answers on which the two judges differ."""
    return [i for i, verdict in official.correct.items() if other.correct[i] != verdict]


def agreement_section(judges: dict[str, Verdicts], key: dict[str, dict]) -> str:
    official = judges[OFFICIAL]
    others = {name: verdicts for name, verdicts in judges.items() if name != OFFICIAL}
    answers = len(official.correct)
    differ = {name: disagreements(official, verdicts) for name, verdicts in others.items()}

    rows = []
    for name, ids in differ.items():
        same = answers - len(ids)
        rows.append([f"{name} and {OFFICIAL}", answers, same, len(ids), f"{same / answers:.1%}"])
    agreement = table(["Judges", "Answers", "Same verdict", "Different", "Agreement"], rows)

    kinds = Counter(key[i]["question_type"] for i in official.correct)
    per_kind = {name: Counter(key[i]["question_type"] for i in ids) for name, ids in differ.items()}
    rows = [[kind, kinds[kind], *(per_kind[name][kind] for name in others)] for kind in KINDS]
    rows.append(["**Total**", answers, *(len(ids) for ids in differ.values())])
    header = ["Kind", "Answers", *(f"{name} differs from {OFFICIAL}" for name in others)]
    return f"{agreement}\n\nDisagreements per kind:\n\n{table(header, rows)}\n"


def accuracy_section(judges: dict[str, Verdicts], key: dict[str, dict]) -> str:
    scores: list[Accuracy] = [accuracy(verdicts.correct, key) for verdicts in judges.values()]
    first = scores[0]
    rows = [[kind, count, *(s.per_kind[kind][0] for s in scores)]
            for kind, (_, count) in first.per_kind.items()]
    rows += [
        ["**Task-averaged**", "", *(s.task_averaged for s in scores)],
        ["**Overall**", first.overall[1], *(s.overall[0] for s in scores)],
        ["**Abstention** (unanswerable questions)", first.abstention[1],
         *(s.abstention[0] for s in scores)],
    ]
    return table(["Kind", "Answers", *judges], rows) + "\n"


def disagreement_list(
    results: dict[str, dict], judges: dict[str, Verdicts], key: dict[str, dict]
) -> str:
    """Every answer on which the three judges do not all agree, in full."""
    parts = []
    for kind in KINDS:
        for question_id in sorted(results):
            raw = key[question_id]
            verdicts = {name: v.correct[question_id] for name, v in judges.items()}
            if raw["question_type"] != kind or len(set(verdicts.values())) == 1:
                continue
            note = ", unanswerable" if is_unanswerable(question_id) else ""
            said = ", ".join(f"{name} {'yes' if v else 'no'}" for name, v in verdicts.items())
            parts.append(f"""\
### {question_id} ({kind}{note})

- **Question:** {in_list(raw["question"])}
- **Correct answer:** {in_list(raw["answer"])}
- **Our answer:** {in_list(results[question_id]["hypothesis"])}
- **Is our answer correct?** {said}
""")
    return "\n".join(parts) or "None.\n"


def report(name: str, results: dict, judges: dict[str, Verdicts], key: dict) -> str:
    models = "\n".join(f"- {label}: `{verdicts.judge}`" for label, verdicts in judges.items())
    return f"""\
# Bridge check: Luna and Sol against GPT-4o

The answers in {name}, judged three times with LongMemEval's prompts:

{models}

The rule (spec section 12.5):

> {RULE}

This file reports the numbers only. It does not decide which judge is used.

## Agreement

{agreement_section(judges, key)}
## Accuracy by each judge

{accuracy_section(judges, key)}
## Every disagreement

{disagreement_list(results, judges, key)}"""


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.bridge_check")
    parser.add_argument("results", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    results = load_results(args.results)
    judges = {
        name: load_verdicts(Path(f"{args.results}.eval-results-{model}"), results)
        for name, model in JUDGES.items()
    }
    key = load_answer_key(args.data, results)
    args.out.write_text(report(str(args.results), results, judges, key), encoding="utf-8")
    print(agreement_section(judges, key))
    print(f"Written to {args.out}")


if __name__ == "__main__":
    main()
