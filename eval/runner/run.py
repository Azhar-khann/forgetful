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
import copy
import hashlib
import os
import sys
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from eval.reader.reader import Read, ReaderError, make_reader
from eval.runner.batch import (
    DATA_FILE,
    add_question_arguments,
    answer_questions,
    checked_ids,
    report,
)
from eval.runner.questions import Question
from eval.runner.service import Send, ServiceError, connect

SEARCH_LIMIT = 30

# Each version's config for POST /users (spec section 10), frozen after task 4.1.
# The half-life was 21 days until 10 December 2026. In task 4.1 both checks, 42 and 84 days, were
# measurably better than 21 (spec section 12.1). 42 was chosen: at 84 days decay barely acts, which
# is the drift towards "off" that section 12.1 warns about, and 42 is the smaller change.
DECAY = {"half_life_days": 42, "fade_cutoff": 0.2}
REINFORCEMENT = {
    "search_top": 5,
    "search_min_similarity": 0.3,
    "search_boost": 0.1,
    "repeat_boost": 0.5,
    # Set from the SAME labels checked by hand in tasks 3.4 and 3.7: every right one had a
    # similarity of 0.807 or more, every wrong one 0.760 or less (spec section 8.2).
    "same_fact_threshold": 0.80,
    "strength_cap": 2.0,
}
# Effort low was chosen by the hand check of task 3.2.
CONSOLIDATION = {"candidate_threshold": 0.6, "candidates_max": 10, "reasoning_effort": "low"}
VERSIONS = {
    "plain": {},
    "decay": {"w": 0.5, "decay": DECAY},
    "reinforce": {"w": 0.5, "reinforcement": REINFORCEMENT},
    "consolidate": {"consolidation": CONSOLIDATION},
    "all": {
        "w": 0.5,
        "decay": DECAY,
        "reinforcement": REINFORCEMENT,
        "consolidation": CONSOLIDATION,
    },
}


@dataclass(frozen=True)
class Variant:
    """A check of task 4.1 (spec section 12.1): a version with exactly one setting changed, run on
    the development set to see how much the results depend on that setting. A variant is not a
    version, so the runner's command refuses it and no test-set run can use it.

    The checks were made against the settings before task 4.1 chose a half-life. decay-half-life-42
    was chosen, so its config is now decay's own, and its run is decay's development result."""

    base: str  # the version it is based on
    block: str  # the block of the config that holds the setting
    setting: str
    value: float

    @property
    def config(self) -> dict:
        config = copy.deepcopy(VERSIONS[self.base])
        if self.setting not in config.get(self.block, {}):
            raise ValueError(f"{self.base} has no setting {self.block}.{self.setting}")
        config[self.block][self.setting] = self.value
        return config


VARIANTS = {
    "decay-half-life-42": Variant("decay", "decay", "half_life_days", 42),
    "decay-half-life-84": Variant("decay", "decay", "half_life_days", 84),
    "reinforce-min-similarity-0.4": Variant(
        "reinforce", "reinforcement", "search_min_similarity", 0.4
    ),
}


def config_of(name: str) -> dict:
    """The config of a version, or of a variant."""
    return VERSIONS[name] if name in VERSIONS else VARIANTS[name].config


def memory_id(question_id: str, version: str) -> str:
    """The question id is hashed because some ids end in _abs, which would tell the memory
    service that the question has no answer (spec section 5)."""
    return f"q_{hashlib.sha256(question_id.encode('utf-8')).hexdigest()[:12]}__{version}"


def run_question(question: Question, version: str, send: Send, read: Read) -> dict:
    """Builds the memory, searches it and answers. Returns the line for the results file.
    `version` names a version, or a variant (task 4.1)."""
    memory = memory_id(question.question_id, version)

    try:
        send("DELETE", f"/users/{memory}")
    except ServiceError as error:
        if error.status != 404:
            raise
    send("POST", "/users", {"id": memory, "config": config_of(version)})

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
    # The days between the last chat and the question end too (spec section 7).
    send("POST", f"/users/{memory}/end-of-day", {"time": search_time})
    notes = send(
        "POST",
        f"/users/{memory}/search",
        {"query": question.text, "time": search_time, "limit": SEARCH_LIMIT},
    )["notes"]
    stats = send("GET", f"/users/{memory}/stats")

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
        "memory": stats,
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
    answer = partial(run_question, version=version, send=send, read=read)
    return answer_questions(ids, version, out, workers, answer, describe, data_file)


def describe(line: dict) -> str:
    notes = sum(session["notes_created"] for session in line["sessions"])
    return f"{len(line['sessions'])} chats, {notes} notes"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval.runner.run")
    parser.add_argument("--version", required=True, choices=VERSIONS)
    add_question_arguments(parser, workers=4)
    args = parser.parse_args(argv)
    ids = checked_ids(parser, args)

    send = connect(os.environ.get("MEMORY_URL") or "http://localhost:3000")
    try:
        read = make_reader()
        done, skipped, failed = run_all(ids, args.version, args.out, args.workers, send, read)
    except (ReaderError, ValueError) as error:
        parser.error(str(error))
    return report(done, skipped, failed)


if __name__ == "__main__":
    sys.exit(main())
