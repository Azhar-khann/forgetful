"""Runs only the reader again, on the notes saved in a results file (task 1.10).

Each new line is the same as the old one, except for the answer, the reader's token counts
and "reread_from". The memory service is not needed.

Usage:
  .venv/bin/python -m eval.runner.reread --results <in> --out <out> [--workers 12]
      [--allow-test]

Questions already in --out are skipped.
"""

import argparse
import json
import sys
from functools import partial
from pathlib import Path

from eval.reader.reader import Read, ReaderError, make_reader
from eval.runner.batch import DATA_FILE, answer_all, finished_ids, refuse_test_set, report
from eval.runner.questions import load_questions


def reread(line: dict, question: str, read: Read, source: str) -> dict:
    """The line with a new answer, from the same notes in the same order."""
    answer, reader = read(question, line["question_date"], line["retrieved"])
    return {**line, "hypothesis": answer, "reader": reader, "reread_from": source}


def reread_all(
    results: Path, out: Path, workers: int, read: Read, data_file: Path = DATA_FILE
) -> tuple[int, int, int]:
    """Rereads the lines that are not in `out` yet. Returns (done, skipped, failed)."""
    if results.resolve() == out.resolve():
        raise ValueError("--results and --out are the same file")
    lines = load_lines(results)
    versions = {line["version"] for line in lines}
    if len(versions) != 1:
        raise ValueError(f"{results} must hold results for exactly one version")
    finished = finished_ids(out, versions.pop())
    todo = [line for line in lines if line["question_id"] not in finished]
    skipped = len(lines) - len(todo)
    if not todo:
        return 0, skipped, 0

    questions = load_questions(data_file, [line["question_id"] for line in todo])
    jobs = {
        line["question_id"]: partial(reread, line, question.text, read, str(results))
        for line, question in zip(todo, questions, strict=True)
    }
    done, failed = answer_all(jobs, out, workers, lambda line: "answered")
    return done, skipped, failed


def load_lines(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval.runner.reread")
    parser.add_argument("--results", required=True, type=Path, help="the results file to reread")
    parser.add_argument("--out", required=True, type=Path, help="the new results file")
    parser.add_argument("--workers", type=int, default=12, help="questions run at the same time")
    parser.add_argument("--allow-test", action="store_true", help="allow test-set questions")
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be at least 1")

    try:
        if not args.allow_test:
            refuse_test_set(parser, [line["question_id"] for line in load_lines(args.results)])
        counts = reread_all(args.results, args.out, args.workers, make_reader())
    except (ReaderError, ValueError, FileNotFoundError) as error:
        parser.error(str(error))
    return report(*counts)


if __name__ == "__main__":
    sys.exit(main())
