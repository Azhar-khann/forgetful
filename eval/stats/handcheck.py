"""Counts how many labels of each effort a hand check found right (task 3.2).

The file is results/dev/consolidation-sample/handcheck.md once every "Right label:" line is
filled in.

Usage:
  .venv/bin/python -m eval.stats.handcheck <handcheck.md>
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


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.handcheck")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    entries = read_entries(args.file.read_text(encoding="utf-8"))
    for effort, right in count_right(entries).items():
        print(f"effort {effort}: {right} of {len(entries)} right")


if __name__ == "__main__":
    main()
