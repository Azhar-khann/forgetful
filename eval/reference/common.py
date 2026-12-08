"""What the two reference points share (spec section 10). They store nothing in the memory
service: the reader gets whole chats in place of notes."""

import argparse
from collections.abc import Callable
from datetime import datetime

from eval.reader.reader import ReaderError
from eval.runner.batch import add_question_arguments, answer_questions, checked_ids, report
from eval.runner.questions import Chat, Question


def message_lines(chat: Chat) -> list[str]:
    return [f"{turn['role']}: {turn['content']}" for turn in chat.turns]


def write_chat(chat: Chat) -> str:
    """The chat as the reader sees it: its date, then its messages."""
    date = datetime.fromisoformat(chat.timestamp).strftime("%Y-%m-%d (%A) %H:%M")
    return "\n".join([f"Chat on {date}:", *message_lines(chat)])


def as_notes(chats: list[Chat]) -> list[dict]:
    """Chats in time order, in the form in which the reader takes notes."""
    return [{"text": write_chat(chat), "created_at": chat.timestamp} for chat in chats]


def list_sessions(question: Question) -> list[dict]:
    """The label table for the results file."""
    return [
        {"label": chat.label, "session_id": chat.session_id, "timestamp": chat.timestamp}
        for chat in question.chats
    ]


def run(
    prog: str,
    version: str,
    workers: int,
    make_answer: Callable[[], Callable[[Question], dict]],
    argv: list[str] | None = None,
) -> int:
    """The command of a reference point. make_answer returns the function that answers one
    question. Returns the exit code."""
    parser = argparse.ArgumentParser(prog=prog)
    add_question_arguments(parser, workers)
    args = parser.parse_args(argv)
    ids = checked_ids(parser, args)
    try:
        counts = answer_questions(
            ids, version, args.out, args.workers, make_answer(),
            lambda line: f"{len(line['sessions'])} chats",
        )
    except (ReaderError, ValueError) as error:
        parser.error(str(error))
    return report(*counts)
