"""Compares a version with plain, question by question (spec section 12.4)."""

import numpy as np

from eval.stats.common import is_unanswerable, table
from eval.stats.reads import VersionRun, kinds_and_overall, mean, number, signed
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


def difference_row(label: str, ids: list[str], plain: VersionRun, other: VersionRun) -> list:
    """The cells under difference_headings, for these questions."""
    if not ids:
        return [label, 0, *["-"] * 4, 0, 0, 0]
    differences = [other.score(i) - plain.score(i) for i in ids]
    low, high = bootstrap_range(differences)
    changes = [other.right(i) - plain.right(i) for i in ids]
    return [
        label,
        len(ids),
        number(mean([plain.score(i) for i in ids])),
        number(mean([other.score(i) for i in ids])),
        f"**{signed(mean(differences))}**",
        f"{signed(low)} to {signed(high)}",
        sum(change > 0 for change in changes),
        sum(change < 0 for change in changes),
        sum(change == 0 for change in changes),
    ]


def difference_headings(first: str, other: VersionRun) -> list[str]:
    return [
        first, "Questions", "plain", other.version, "Difference", "95% range", "Up", "Down", "Same"
    ]


def difference_table(plain: VersionRun, other: VersionRun, key: dict[str, dict]) -> str:
    rows = [
        difference_row(label, ids, plain, other)
        for label, ids in kinds_and_overall(plain, key).items()
    ]
    return table(difference_headings("Kind", other), rows)


def forgotten_section(plain: VersionRun, other: VersionRun, key: dict[str, dict]) -> str:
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
    rows = [difference_row(label, group, plain, other) for label, group in groups.items()]
    return f"""\
## Difference by what was forgotten

A question can be in more than one of the first three rows.

{table(difference_headings("What was forgotten", other), rows)}

"""


def changed_table(
    plain: VersionRun, other: VersionRun, key: dict[str, dict], different: dict[str, bool]
) -> str:
    changed = [i for i in sorted(plain.results) if other.right(i) != plain.right(i)]
    # The largest falls first.
    changed.sort(key=lambda i: other.right(i) - plain.right(i))
    rows = [
        [
            i,
            key[i]["question_type"],
            f"{plain.right(i)} of 3",
            f"{other.right(i)} of 3",
            {True: "other notes", False: "another order"}.get(different.get(i), "the same"),
        ]
        for i in changed
    ]
    if not rows:
        return "None."
    return table(["Question", "Kind", "plain", other.version, "Notes returned"], rows)


def stale_section(plain: VersionRun, other: VersionRun, key: dict[str, dict]) -> str:
    ids = stale_questions(plain.results, key)
    stale = {
        run.version: {i for i in ids if stale_evidence(run.results[i], key[i])}
        for run in (plain, other)
    }
    one, two = stale["plain"], stale[other.version]
    replaced = [i for i in ids if old_value_replaced(other.results[i], key[i])]
    rows = [
        [version, len(ids), f"{number(len(found) / len(ids))} ({len(found)})"]
        for version, found in stale.items()
    ]

    def listed(found: set[str]) -> str:
        return ", ".join(f"`{i}`" for i in sorted(found)) or "none"

    return f"""\
## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

{table(["Version", "Questions", "Stale evidence returned"], rows)}

- No longer returned with {other.version}: {listed(one - two)}
- Returned only with {other.version}: {listed(two - one)}
- Old value replaced with {other.version}, counted by note: {listed(set(replaced))}
"""


def versus_plain(plain: VersionRun, other: VersionRun, key: dict[str, dict]) -> str:
    if plain.results.keys() != other.results.keys():
        raise ValueError("the two runs do not hold the same questions")
    if {read.judge for read in plain.verdicts} != {read.judge for read in other.verdicts}:
        raise ValueError("the two runs were judged by different models")
    different = different_notes(plain.results, other.results)
    return f"""\
# {other.version} against plain

- Questions: {len(plain.results)}
- Questions that got other notes than plain: {sum(different.values())}
- Questions that got the same notes in another order: {len(different) - sum(different.values())}
- Questions that got exactly the same notes: {len(plain.results) - len(different)}

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is this
version's score minus plain's. Its 95% range comes from {RESAMPLES:,} bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

{difference_table(plain, other, key)}

{forgotten_section(plain, other, key)}\
{stale_section(plain, other, key)}
## Every question whose score changed

{changed_table(plain, other, key, different)}
"""
