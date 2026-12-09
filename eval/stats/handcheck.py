"""Counts the labels a hand check found right.

- Task 3.2: results/dev/consolidation-sample/handcheck.md, once every "Right label:" line is
  filled in; counted for each effort.
- Task 3.4 on: a run's decisions.md, once every "Right?" line says yes or no; counted by
  relation.

Usage:
  .venv/bin/python -m eval.stats.handcheck <handcheck.md>
  .venv/bin/python -m eval.stats.handcheck --decisions <decisions.md>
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


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.handcheck")
    parser.add_argument("--decisions", action="store_true",
                        help="count a run's decisions.md by relation")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    text = args.file.read_text(encoding="utf-8")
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
