"""The full-history reference point: the reader gets every chat, oldest first (spec section
10). That is about 100,000 tokens per question.

Usage:
  .venv/bin/python -m eval.reference.full_history --questions <ids> --out <file>
      [--workers 4] [--allow-test]
"""

import sys
from collections.abc import Callable
from functools import partial

from eval.reader.reader import Read, make_reader
from eval.reference.common import as_notes, list_sessions, run
from eval.runner.questions import Question

VERSION = "full-history"


def answer_question(question: Question, read: Read) -> dict:
    """Answers from the whole history. Returns the line for the results file."""
    answer, reader = read(question.text, question.date, as_notes(question.chats))
    return {
        "question_id": question.question_id,
        "hypothesis": answer,
        "version": VERSION,
        "question_date": question.date,
        "sessions": list_sessions(question),
        "reader": reader,
    }


def make_answer() -> Callable[[Question], dict]:
    return partial(answer_question, read=make_reader())


def main(argv: list[str] | None = None) -> int:
    return run("eval.reference.full_history", VERSION, 4, make_answer, argv)


if __name__ == "__main__":
    sys.exit(main())
