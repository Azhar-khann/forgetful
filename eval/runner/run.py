"""Runs LongMemEval questions through the memory service and the reader (task 1.5).

For each question it builds a fresh memory from the question's chats, searches it with
the question, has the reader answer from the notes found, and adds one line to the
results file. The memory service must be running (cd engine && npm run start).

Usage:
  .venv/bin/python -m eval.runner.run --version plain --questions <ids> --out <file>
      [--workers 4] [--allow-test]

--questions is a file with one id per line, or ids separated by commas. Questions already
in --out are skipped, so a run that stopped can be started again.
"""

import argparse
import hashlib
import os
import sys
from functools import partial
from pathlib import Path

from eval.reader.reader import Read, ReaderError, make_reader
from eval.runner.batch import DATA_FILE, answer_all, finished_ids, refuse_test_set, report
from eval.runner.questions import Question, load_questions
from eval.runner.service import Send, ServiceError, connect

SEARCH_LIMIT = 30

# Each version's config for POST /users. Each rule's task adds its version.
VERSIONS = {"plain": {}}


def memory_id(question_id: str, version: str) -> str:
    """The question id is hashed because some ids end in _abs, which would tell the memory
    service that the question has no answer (spec section 5)."""
    return f"q_{hashlib.sha256(question_id.encode('utf-8')).hexdigest()[:12]}__{version}"


def run_question(question: Question, version: str, send: Send, read: Read) -> dict:
    """Builds the memory, searches it and answers. Returns the line for the results file."""
    memory = memory_id(question.question_id, version)

    try:
        send("DELETE", f"/users/{memory}")
    except ServiceError as error:
        if error.status != 404:
            raise
    send("POST", "/users", {"id": memory, "config": VERSIONS[version]})

    sessions = []
    for chat in question.chats:
        saved = send(
            "POST",
            f"/users/{memory}/sessions",
            {"label": chat.label, "timestamp": chat.timestamp, "turns": chat.turns},
        )
        sessions.append(
            {
                "label": chat.label,
                "session_id": chat.session_id,
                "timestamp": chat.timestamp,
                "notes_created": saved["notes_created"],
                "messages_with_notes": saved["messages_with_notes"],
            }
        )

    # Some questions are dated before their last chats, and the clock never moves
    # backwards (spec section 7). The reader still gets the question's own date.
    search_time = max(question.date, question.chats[-1].timestamp)
    notes = send(
        "POST",
        f"/users/{memory}/search",
        {"query": question.text, "time": search_time, "limit": SEARCH_LIMIT},
    )["notes"]

    answer, reader = read(question.text, question.date, notes)
    return {
        "question_id": question.question_id,
        "hypothesis": answer,
        "version": version,
        "memory_id": memory,
        "question_date": question.date,
        "search_time": search_time,
        "sessions": sessions,
        "retrieved": notes,
        "reader": reader,
    }


def run_all(
    ids: list[str],
    version: str,
    out: Path,
    workers: int,
    send: Send,
    read: Read,
    data_file: Path = DATA_FILE,
) -> tuple[int, int, int]:
    """Runs the questions that are not in `out` yet. Returns (done, skipped, failed)."""
    finished = finished_ids(out, version)
    todo = [question_id for question_id in ids if question_id not in finished]
    skipped = len(ids) - len(todo)
    if not todo:
        return 0, skipped, 0

    jobs = {
        question.question_id: partial(run_question, question, version, send, read)
        for question in load_questions(data_file, todo)
    }
    done, failed = answer_all(jobs, out, workers, describe)
    return done, skipped, failed


def describe(line: dict) -> str:
    notes = sum(session["notes_created"] for session in line["sessions"])
    return f"{len(line['sessions'])} chats, {notes} notes"


def read_ids(value: str) -> list[str]:
    """The ids in a file, or in a list separated by commas, each once."""
    text = Path(value).read_text(encoding="utf-8") if Path(value).is_file() else value
    return list(dict.fromkeys(text.replace(",", " ").split()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval.runner.run")
    parser.add_argument("--version", required=True, choices=VERSIONS)
    parser.add_argument("--questions", required=True, help="a file of ids, or ids with commas")
    parser.add_argument("--out", required=True, type=Path, help="the results file")
    parser.add_argument("--workers", type=int, default=4, help="questions run at the same time")
    parser.add_argument("--allow-test", action="store_true", help="allow test-set questions")
    args = parser.parse_args(argv)

    ids = read_ids(args.questions)
    if not ids:
        parser.error("--questions names no questions")
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    if not args.allow_test:
        refuse_test_set(parser, ids)

    send = connect(os.environ.get("MEMORY_URL") or "http://localhost:3000")
    try:
        read = make_reader()
        done, skipped, failed = run_all(ids, args.version, args.out, args.workers, send, read)
    except (ReaderError, ValueError) as error:
        parser.error(str(error))
    return report(done, skipped, failed)


if __name__ == "__main__":
    sys.exit(main())
