"""Reads LongMemEval questions and keeps only what the runner may use.

The answer key (question_type, answer, answer_session_ids and has_answer) is dropped
here, so the rest of the runner never holds it.
"""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

DATE_FORMAT = "%Y/%m/%d (%a) %H:%M"


@dataclass(frozen=True)
class Chat:
    label: str  # the chat's position in time order, for example "s07"
    session_id: str  # the raw id: for the results file only, never sent to the service
    timestamp: str
    turns: list[dict]  # only role and content


@dataclass(frozen=True)
class Question:
    question_id: str
    text: str
    date: str
    chats: list[Chat]  # in time order


def to_time(value: str) -> str:
    """Turns "2023/08/16 (Wed) 09:37" into "2023-08-16T09:37:00"."""
    return datetime.strptime(value, DATE_FORMAT).isoformat()


def parse_question(raw: dict) -> Question:
    history = zip(
        raw["haystack_dates"], raw["haystack_session_ids"], raw["haystack_sessions"], strict=True
    )
    dated = [(to_time(date), session_id, turns) for date, session_id, turns in history]
    # Sorting by the time alone keeps chats with the same time in their order in the file.
    dated.sort(key=lambda chat: chat[0])
    return Question(
        question_id=raw["question_id"],
        text=raw["question"],
        date=to_time(raw["question_date"]),
        chats=[
            Chat(
                label=f"s{position:02d}",
                session_id=session_id,
                timestamp=timestamp,
                turns=[{"role": turn["role"], "content": turn["content"]} for turn in turns],
            )
            for position, (timestamp, session_id, turns) in enumerate(dated, start=1)
        ],
    )


def load_questions(data_file: Path, ids: list[str]) -> list[Question]:
    """The questions with these ids, in this order."""
    with open(data_file, encoding="utf-8") as f:
        by_id = {raw["question_id"]: raw for raw in json.load(f)}
    unknown = [question_id for question_id in ids if question_id not in by_id]
    if unknown:
        raise ValueError(f"not in {data_file.name}: {', '.join(unknown)}")
    return [parse_question(by_id[question_id]) for question_id in ids]
