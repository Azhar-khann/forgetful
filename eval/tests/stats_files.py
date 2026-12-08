"""Small made-up results, eval-results and data files for the scoring tests."""

import json
from pathlib import Path


def question(question_id, kind, evidence=("answer_1",), **fields):
    """An entry in the data file."""
    return {
        "question_id": question_id,
        "question_type": kind,
        "question": f"Question {question_id}?",
        "answer": f"Answer {question_id}.",
        "answer_session_ids": list(evidence),
        **fields,
    }


def result(question_id, returned=(), **fields):
    """A line in the results file. Its chats are s01 (filler), s02 (answer_1) and s03
    (answer_2). `returned` gives the source labels of each note returned, best first."""
    return {
        "question_id": question_id,
        "hypothesis": f"Our answer {question_id}.",
        "version": "plain",
        "question_date": "2023-05-20T10:00:00",
        "sessions": [
            {"label": "s01", "session_id": "filler_1", "notes_created": 5},
            {"label": "s02", "session_id": "answer_1", "notes_created": 3},
            {"label": "s03", "session_id": "answer_2", "notes_created": 0},
        ],
        "retrieved": [{"source_sessions": list(labels)} for labels in returned],
        "reader": {
            "input_tokens": 1000,
            "cached_tokens": 0,
            "cache_write_tokens": 0,
            "output_tokens": 50,
            "reasoning_tokens": 10,
        },
        **fields,
    }


def judged(line, label, judge="judge-1"):
    """A line in an eval-results file, as evaluate_qa.py writes it."""
    return {**line, "autoeval_label": {"model": judge, "label": label}}


def write_lines(path: Path, lines) -> Path:
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return path
