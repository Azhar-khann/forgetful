"""Small made-up results, eval-results and data files for the scoring tests."""

import json
from pathlib import Path


# The evidence messages, by position from 1: answer_1 has one, answer_2 two, and answer_3
# is an evidence chat without any.
EVIDENCE_MESSAGES = {"filler_1": [], "answer_1": [3], "answer_2": [2, 3], "answer_3": []}


def chat(session_id, is_evidence):
    """Four messages, alternately from the user and the assistant."""
    turns = [
        {"role": "assistant" if number % 2 == 0 else "user", "content": f"{session_id} {number}"}
        for number in (1, 2, 3, 4)
    ]
    if is_evidence:
        for number, turn in enumerate(turns, start=1):
            turn["has_answer"] = number in EVIDENCE_MESSAGES[session_id]
    return turns


def question(question_id, kind, evidence=("answer_1",), **fields):
    """An entry in the data file."""
    ids = list(reversed(EVIDENCE_MESSAGES))  # not in time order
    return {
        "question_id": question_id,
        "question_type": kind,
        "question": f"Question {question_id}?",
        "answer": f"Answer {question_id}.",
        "answer_session_ids": list(evidence),
        "haystack_session_ids": ids,
        "haystack_sessions": [chat(session_id, session_id in evidence) for session_id in ids],
        **fields,
    }


def result(question_id, returned=(), **fields):
    """A line in the results file. Its chats are s01 (filler_1), s02 (answer_1), s03
    (answer_2) and s04 (answer_3). `returned` gives the source messages of each note
    returned, best first, for example [["s01:2"], ["s02:3", "s02:4"]]."""
    return {
        "question_id": question_id,
        "hypothesis": f"Our answer {question_id}.",
        "version": "plain",
        "question_date": "2023-05-20T10:00:00",
        "sessions": [
            {"label": "s01", "session_id": "filler_1", "notes_created": 5,
             "messages_with_notes": [1, 2, 4]},
            {"label": "s02", "session_id": "answer_1", "notes_created": 3,
             "messages_with_notes": [1, 3]},
            {"label": "s03", "session_id": "answer_2", "notes_created": 1,
             "messages_with_notes": [3]},
            {"label": "s04", "session_id": "answer_3", "notes_created": 0,
             "messages_with_notes": []},
        ],
        "retrieved": [
            {
                "source_sessions": sorted({message.split(":")[0] for message in messages}),
                "source_messages": list(messages),
            }
            for messages in returned
        ],
        "reader": {
            "input_tokens": 1000,
            "cached_tokens": 0,
            "cache_write_tokens": 0,
            "output_tokens": 50,
            "reasoning_tokens": 10,
        },
        **fields,
    }


def reference_result(question_id, version, returned=None):
    """A line of a reference point's results file, with the same chats as result().
    `returned` gives the labels of the chats raw-search returned, best first."""
    line = result(question_id, version=version)
    del line["retrieved"]
    line["sessions"] = [
        {"label": chat["label"], "session_id": chat["session_id"]} for chat in line["sessions"]
    ]
    if returned is not None:
        line["retrieved"] = [{"label": label, "similarity": 0.5} for label in returned]
        line["embedding"] = {"model": "embedder", "input_tokens": 2000}
    return line


def judged(line, label, judge="judge-1"):
    """A line in an eval-results file, as evaluate_qa.py writes it."""
    return {**line, "autoeval_label": {"model": judge, "label": label}}


def write_lines(path: Path, lines) -> Path:
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return path
