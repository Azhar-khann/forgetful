"""Lists the evidence messages that produced no note (task 1.9).

Only those of the answerable questions. By default the file is written next to the
results file: plain.jsonl gives plain-coverage.md.

Usage:
  .venv/bin/python -m eval.stats.coverage <results file> <data file> [--out <file>]
"""

import argparse
from pathlib import Path

from eval.stats.answers import in_list
from eval.stats.common import (
    KINDS,
    evidence_messages,
    is_unanswerable,
    load_answer_key,
    load_results,
)

CHARACTERS = 800


def list_missed(name: str, results: dict[str, dict], key: dict[str, dict]) -> str:
    total = 0
    entries = []
    for kind in KINDS:
        for question_id in sorted(results):
            raw = key[question_id]
            if raw["question_type"] != kind or is_unanswerable(question_id):
                continue
            for message in evidence_messages(results[question_id], raw):
                total += 1
                if message.has_note:
                    continue
                start = message.content[:CHARACTERS]
                quoted = "\n".join(f"> {text}" for text in start.splitlines())
                entries.append(f"""\
## {question_id}, {message.id}

- **Kind:** {kind}
- **Question:** {in_list(raw["question"])}
- **Correct answer:** {in_list(raw["answer"])}
- **Message:** {message.id}, from the {message.role}

{quoted}
""")
    heading = f"""\
# Evidence messages without a note in {name}

{len(entries)} of the {total} evidence messages of the answerable questions produced no note.
Each is shown with its first {CHARACTERS} characters.
"""
    return "\n".join([heading, *entries])


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.coverage")
    parser.add_argument("results", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    results = load_results(args.results)
    key = load_answer_key(args.data, results)
    out = args.out or args.results.with_name(f"{args.results.stem}-coverage.md")
    out.write_text(list_missed(str(args.results), results, key), encoding="utf-8")
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
