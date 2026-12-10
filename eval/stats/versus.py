"""Compares a run with another, question by question (spec section 12.4): a version with plain,
and from task 4.1 any run with any other, such as a check with the version it is based on.

Usage:
  .venv/bin/python -m eval.stats.versus <base run folder> <other run folder> [--out <file>]

The difference is the other run's score minus the base's. Each run is named by its version, or,
when both hold the same version, by its folder under results/dev/.
"""

import argparse
from pathlib import Path

import numpy as np

from eval.runner.batch import DATA_FILE
from eval.stats.common import is_unanswerable, load_answer_key, table
from eval.stats.reads import VersionRun, kinds_and_overall, load_run, mean, number, signed
from eval.stats.version import (
    forgotten_evidence,
    old_value_replaced,
    split_wrongly,
    stale_evidence,
    stale_questions,
)

RESAMPLES = 10_000
SEED = 20261208


def bootstrap_range(values: list[float], seed: int = SEED) -> tuple[float, float]:
    """The 95% range of the mean: the values are resampled 10,000 times, each time as many as
    there are, with repeats, and the middle 95% of the resamples' means is the range."""
    if not values:
        return float("nan"), float("nan")
    values = np.asarray(values, dtype=float)
    picks = np.random.default_rng(seed).integers(len(values), size=(RESAMPLES, len(values)))
    low, high = np.percentile(values[picks].mean(axis=1), [2.5, 97.5])
    return float(low), float(high)


def returned_texts(line: dict) -> list[str]:
    return [note["text"] for note in line["retrieved"]]


def different_notes(first: dict[str, dict], second: dict[str, dict]) -> dict[str, bool]:
    """The questions whose returned notes are not the same, in the same order. The value says
    whether the notes themselves differ, and not only their order."""
    different = {}
    for question_id, line in first.items():
        one, two = returned_texts(line), returned_texts(second[question_id])
        if one != two:
            different[question_id] = sorted(one) != sorted(two)
    return different


def difference_row(label: str, ids: list[str], base: VersionRun, other: VersionRun) -> list:
    """The cells under difference_headings, for these questions."""
    if not ids:
        return [label, 0, *["-"] * 4, 0, 0, 0]
    differences = [other.score(i) - base.score(i) for i in ids]
    low, high = bootstrap_range(differences)
    changes = [other.right(i) - base.right(i) for i in ids]
    return [
        label,
        len(ids),
        number(mean([base.score(i) for i in ids])),
        number(mean([other.score(i) for i in ids])),
        f"**{signed(mean(differences))}**",
        f"{signed(low)} to {signed(high)}",
        sum(change > 0 for change in changes),
        sum(change < 0 for change in changes),
        sum(change == 0 for change in changes),
    ]


def difference_headings(first: str, names: tuple[str, str]) -> list[str]:
    return [first, "Questions", *names, "Difference", "95% range", "Up", "Down", "Same"]


def difference_table(
    base: VersionRun, other: VersionRun, key: dict[str, dict], names: tuple[str, str]
) -> str:
    rows = [
        difference_row(label, ids, base, other)
        for label, ids in kinds_and_overall(base, key).items()
    ]
    return table(difference_headings("Kind", names), rows)


def forgotten_section(
    base: VersionRun, other: VersionRun, key: dict[str, dict], names: tuple[str, str]
) -> str:
    """Empty if every note of every question is still active."""
    ids = sorted(other.results)
    counts = {i: other.results[i]["memory"]["notes"] for i in ids}
    inactive = [i for i in ids if counts[i]["active"] < counts[i]["total"]]
    if not inactive:
        return ""
    forgotten = {
        i: forgotten_evidence(other.results[i], key[i]) for i in ids if not is_unanswerable(i)
    }
    wrongly = [i for i, evidence in forgotten.items() if evidence.wrongly]
    split = {i: split_wrongly(other.results[i], forgotten[i]) for i in wrongly}
    old_values = [i for i, evidence in forgotten.items() if evidence.old_values]
    groups = {
        "Evidence wrongly forgotten, no note left": [i for i in wrongly if split[i][0]],
        "Evidence wrongly forgotten, replaced by an update": [i for i in wrongly if split[i][1]],
        "Old value forgotten": old_values,
        "Notes forgotten, but no evidence": sorted({*inactive} - {*wrongly} - {*old_values}),
        "Every note still active": [i for i in ids if i not in inactive],
    }
    rows = [difference_row(label, group, base, other) for label, group in groups.items()]
    return f"""\
## Difference by what was forgotten

What {names[1]} forgot. A question can be in more than one of the first three rows.

{table(difference_headings("What was forgotten", names), rows)}

"""


def changed_table(
    base: VersionRun,
    other: VersionRun,
    key: dict[str, dict],
    different: dict[str, bool],
    names: tuple[str, str],
) -> str:
    changed = [i for i in sorted(base.results) if other.right(i) != base.right(i)]
    # The largest falls first.
    changed.sort(key=lambda i: other.right(i) - base.right(i))
    rows = [
        [
            i,
            key[i]["question_type"],
            f"{base.right(i)} of 3",
            f"{other.right(i)} of 3",
            {True: "other notes", False: "another order"}.get(different.get(i), "the same"),
        ]
        for i in changed
    ]
    if not rows:
        return "None."
    return table(["Question", "Kind", *names, "Notes returned"], rows)


def stale_section(
    base: VersionRun, other: VersionRun, key: dict[str, dict], names: tuple[str, str]
) -> str:
    ids = stale_questions(base.results, key)
    one, two = (
        {i for i in ids if stale_evidence(run.results[i], key[i])} for run in (base, other)
    )
    replaced = [i for i in ids if old_value_replaced(other.results[i], key[i])]
    rows = [
        [name, len(ids), f"{number(len(found) / len(ids))} ({len(found)})"]
        for name, found in zip(names, (one, two), strict=True)
    ]

    def listed(found: set[str]) -> str:
        return ", ".join(f"`{i}`" for i in sorted(found)) or "none"

    return f"""\
## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

{table(["Version", "Questions", "Stale evidence returned"], rows)}

- No longer returned with {names[1]}: {listed(one - two)}
- Returned only with {names[1]}: {listed(two - one)}
- Old value replaced with {names[1]}, counted by note: {listed(set(replaced))}
"""


def difference(
    base: VersionRun, other: VersionRun, ids: list[str]
) -> tuple[float, float, float]:
    """The other run's accuracy minus the base's on these questions, with its 95% range."""
    differences = [other.score(i) - base.score(i) for i in ids]
    return mean(differences), *bootstrap_range(differences)


def overall_difference(base: VersionRun, other: VersionRun) -> tuple[float, float, float]:
    """The difference over all the questions, in order of id, as in the tables."""
    return difference(base, other, sorted(base.results))


def versus(
    base: VersionRun,
    other: VersionRun,
    key: dict[str, dict],
    names: tuple[str, str] | None = None,
) -> str:
    """The comparison of `other` with `base`. The runs are named by their versions unless
    `names` gives other names."""
    names = names or (base.version, other.version)
    if names[0] == names[1]:
        raise ValueError(f"both runs are named {names[0]}; give them different names")
    if base.results.keys() != other.results.keys():
        raise ValueError("the two runs do not hold the same questions")
    if {read.judge for read in base.verdicts} != {read.judge for read in other.verdicts}:
        raise ValueError("the two runs were judged by different models")
    different = different_notes(base.results, other.results)
    return f"""\
# {names[1]} against {names[0]}

- Questions: {len(base.results)}
- Questions that got other notes than {names[0]}: {sum(different.values())}
- Questions that got the same notes in another order: {len(different) - sum(different.values())}
- Questions that got exactly the same notes: {len(base.results) - len(different)}

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is {names[1]}'s
score minus {names[0]}'s. Its 95% range comes from {RESAMPLES:,} bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

{difference_table(base, other, key, names)}

{forgotten_section(base, other, key, names)}\
{stale_section(base, other, key, names)}
## Every question whose score changed

{changed_table(base, other, key, different, names)}
"""


def run_names(base: Path, other: Path, versions: tuple[str, str]) -> tuple[str, str]:
    """Each run's version, or, when both hold the same version, each run's folder under
    results/dev/ (or its whole path, if it is elsewhere)."""
    if versions[0] != versions[1]:
        return versions

    def folder(path: Path) -> str:
        parts = path.resolve().parts
        for i in range(len(parts) - 1):
            if parts[i:i + 2] == ("results", "dev"):
                return "/".join(parts[i + 2:])
        return str(path)
    return folder(base), folder(other)


def compare_folders(base: Path, other: Path, data_file: Path = DATA_FILE) -> str:
    one, two = load_run(base), load_run(other)
    names = run_names(base, other, (one.version, two.version))
    return versus(one, two, load_answer_key(data_file, one.results), names)


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.versus")
    parser.add_argument("base", type=Path, help="the run compared with, such as results/dev/plain")
    parser.add_argument("other", type=Path, help="the run compared")
    parser.add_argument("--out", type=Path, help="where to write the comparison")
    args = parser.parse_args()
    try:
        text = compare_folders(args.base, args.other)
    except (ValueError, FileNotFoundError) as error:
        parser.error(str(error))
    print(text)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"Written to {args.out}")


if __name__ == "__main__":
    main()
