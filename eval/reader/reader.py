"""The reader: writes an answer from the notes the memory service found (spec section 9)."""

import os
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from openai import AuthenticationError, OpenAI

from eval.reader.prompt import INSTRUCTIONS, NO_NOTES, QUESTION

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

MODEL = "gpt-6-luna"

# read(question, question_date, notes) returns the answer, and the model with its token
# counts for the results file.
Read = Callable[[str, str, list[dict]], tuple[str, dict]]


class ReaderError(Exception):
    """The reader gave no usable answer."""


def make_reader() -> Read:
    client = OpenAI(api_key=load_api_key(), max_retries=3)

    def read(question: str, question_date: str, notes: list[dict]) -> tuple[str, dict]:
        request = build_request(question, question_date, notes)
        try:
            completion = client.chat.completions.create(**request)
        except AuthenticationError:
            # OpenAI's own message quotes part of the key.
            raise ReaderError("OpenAI refused the API key") from None
        return parse_reply(completion)

    return read


def build_request(question: str, question_date: str, notes: list[dict]) -> dict:
    # Sorting by the time alone keeps notes with the same time in their search order.
    oldest_first = sorted(notes, key=lambda note: note["created_at"])
    content = QUESTION.format(
        today=datetime.fromisoformat(question_date).strftime("%Y-%m-%d (%A) %H:%M"),
        notes="\n".join(f"- {note['text']}" for note in oldest_first) or NO_NOTES,
        question=question,
    )
    return {
        "model": MODEL,
        # Luna rejects a temperature at this effort (spec section 4), so none is set.
        "reasoning_effort": "low",
        "max_completion_tokens": 4000,
        # Prompt caching off, as in engine/src/models/client.ts.
        "prompt_cache_options": {"mode": "explicit"},
        "messages": [
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": content},
        ],
    }


def parse_reply(completion) -> tuple[str, dict]:
    choice = completion.choices[0]
    if choice.finish_reason != "stop":
        raise ReaderError(f'the answer stopped early, with "{choice.finish_reason}"')
    answer = (choice.message.content or "").strip()
    if not answer:
        raise ReaderError("the answer is empty")

    usage = completion.usage
    prompt = usage.prompt_tokens_details
    output = usage.completion_tokens_details
    return answer, {
        "model": MODEL,
        "input_tokens": usage.prompt_tokens,
        "cached_tokens": getattr(prompt, "cached_tokens", None) or 0,
        "cache_write_tokens": getattr(prompt, "cache_write_tokens", None) or 0,
        "output_tokens": usage.completion_tokens,
        "reasoning_tokens": getattr(output, "reasoning_tokens", None) or 0,
    }


def load_api_key() -> str:
    """OPENAI_API_KEY from the environment or, failing that, from .env at the repo root."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key and ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "OPENAI_API_KEY":
                key = value.strip().strip("\"'")
    if not key:
        raise ReaderError("OPENAI_API_KEY is not set")
    return key
