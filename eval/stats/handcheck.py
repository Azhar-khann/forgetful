"""Counts the labels a hand check found right.

- Task 3.2: results/dev/consolidation-sample/handcheck.md, once every "Right label:" line is
  filled in; counted for each effort.
- Task 3.4 on: a run's decisions.md, once every "Right?" line says yes or no; counted by
  relation.
- Task 3.7 on: a run's dropped.md, once every "Would the label have been right?" line says yes
  or no; counted by relation and by why the pair was dropped. The quote check records two
  reasons: a quote not in its note, and a quote also in another note of the call. A quote not in
  its note is either a mix-up, where the model described and quoted the other note, or a quote
  not copied exactly; only reading the pair tells them apart, so the mix-ups found by reading are
  given with --mixups.

Usage:
  .venv/bin/python -m eval.stats.handcheck <handcheck.md>
  .venv/bin/python -m eval.stats.handcheck --decisions <decisions.md>
  .venv/bin/python -m eval.stats.handcheck --dropped <dropped.md> [--mixups 4,5,7]
"""

import argparse
import re
from pathlib import Path

LABELS = ("SAME", "UPDATES", "REMOVES", "UNRELATED")
ENTRY = re.compile(r"^### (\d+)\. .*?(?=^### |\Z)", re.M | re.S)


def read_entries(text: str) -> dict[int, dict[str, str]]:
    """For each pair, by its number: each effort's label and the right one."""
    entries = {}
    for match in ENTRY.finditer(text):
        entry = match.group(0)
        labels = dict(re.findall(r"^- \*\*Effort (\w+):\*\* (\w+)", entry, re.M))
        right = re.search(r"^Right label: *(\w*)", entry, re.M)
        if not right or right[1] not in LABELS:
            raise ValueError(f"pair {match[1]} has no right label")
        entries[int(match[1])] = {**labels, "right": right[1]}
    return entries


def count_right(entries: dict[int, dict[str, str]]) -> dict[str, int]:
    efforts = [effort for effort in next(iter(entries.values())) if effort != "right"]
    return {
        effort: sum(entry[effort] == entry["right"] for entry in entries.values())
        for effort in efforts
    }


DECISION = re.compile(r"^### (\d+)\. (SAME|UPDATES|REMOVES),")


def read_decisions(text: str) -> dict[int, tuple[str, bool]]:
    """For each applied label, by its number: its relation and whether it was right."""
    decisions = {}
    for match in ENTRY.finditer(text):
        entry = match.group(0)
        relation = DECISION.match(entry)
        right = re.search(r"^Right\? *(\w*)", entry, re.M)
        if not relation or not right or right[1] not in ("yes", "no"):
            raise ValueError(f"decision {match[1]} has no relation or no yes or no")
        decisions[int(match[1])] = (relation[2], right[1] == "yes")
    return decisions


def count_decisions(decisions: dict[int, tuple[str, bool]]) -> dict[str, tuple[int, int]]:
    """Right and checked, by relation, in the order the relations first appear."""
    counts: dict[str, tuple[int, int]] = {}
    for relation, right in decisions.values():
        done, total = counts.get(relation, (0, 0))
        counts[relation] = (done + right, total + 1)
    return counts


WHY_DROPPED = re.compile(r"^- \*\*Why dropped:\*\* .*? quote is (not in|also in) note \d+$",
                         re.M)
MIXUP = "mix-up"
NOT_COPIED = "quote not copied exactly"
IN_TWO_NOTES = "quote also in another note of the call"
REASONS = (MIXUP, NOT_COPIED, IN_TWO_NOTES)


def read_dropped(text: str, mixups: set[int] = frozenset()) -> dict[int, tuple[str, str, bool]]:
    """For each dropped pair, by its number: its relation, why it was dropped, and whether the
    label would have been right."""
    dropped = {}
    for match in ENTRY.finditer(text):
        entry, number = match.group(0), int(match[1])
        relation = DECISION.match(entry)
        why = WHY_DROPPED.search(entry)
        right = re.search(r"^Would the label have been right\? *(\w*)", entry, re.M)
        if not relation or not why or not right or right[1] not in ("yes", "no"):
            raise ValueError(f"pair {number} has no relation, no reason or no yes or no")
        if why[1] == "also in":
            if number in mixups:
                raise ValueError(f"pair {number} was dropped for a quote in two notes, "
                                 "so it is not a mix-up")
            reason = IN_TWO_NOTES
        else:
            reason = MIXUP if number in mixups else NOT_COPIED
        dropped[number] = (relation[2], reason, right[1] == "yes")
    if missing := sorted(mixups - dropped.keys()):
        raise ValueError(f"no dropped pair {missing}")
    return dropped


def count_dropped(dropped: dict[int, tuple[str, str, bool]]) -> dict[str, tuple[int, int]]:
    """Right and checked, by relation in the order they first appear, then by reason."""
    counts = count_decisions({n: (relation, right) for n, (relation, _, right) in dropped.items()})
    for reason in REASONS:
        right = [ok for _, why, ok in dropped.values() if why == reason]
        if right:
            counts[reason] = (sum(right), len(right))
    return counts


def numbers(text: str) -> set[int]:
    return {int(n) for n in text.split(",") if n.strip()}


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.handcheck")
    parser.add_argument("--decisions", action="store_true",
                        help="count a run's decisions.md by relation")
    parser.add_argument("--dropped", action="store_true",
                        help="count a run's dropped.md by relation and reason")
    parser.add_argument("--mixups", type=numbers, default=set(),
                        help="the dropped pairs read as mix-ups, such as 4,5,7")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    text = args.file.read_text(encoding="utf-8")
    if args.dropped:
        dropped = read_dropped(text, args.mixups)
        right = sum(ok for _, _, ok in dropped.values())
        print(f"{right} of {len(dropped)} would have been right, {len(dropped) - right} wrong")
        for name, (done, total) in count_dropped(dropped).items():
            pairs = [str(n) for n, (relation, why, _) in dropped.items() if name in (relation, why)]
            print(f"{name}: {done} of {total} right (pairs {', '.join(pairs)})")
        return
    if args.decisions:
        decisions = read_decisions(text)
        right = sum(ok for _, ok in decisions.values())
        print(f"{right} of {len(decisions)} right")
        for relation, (done, total) in count_decisions(decisions).items():
            print(f"{relation}: {done} of {total} right")
        return
    entries = read_entries(text)
    for effort, right in count_right(entries).items():
        print(f"effort {effort}: {right} of {len(entries)} right")


if __name__ == "__main__":
    main()
