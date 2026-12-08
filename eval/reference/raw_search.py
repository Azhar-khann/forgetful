"""The raw-search reference point: ordinary RAG, without fact extraction (spec section 10).

Each chat is turned into one embedding. The 10 chats most similar to the question go to
the reader, whole, oldest first.

Usage:
  .venv/bin/python -m eval.reference.raw_search --questions <ids> --out <file>
      [--workers 12] [--allow-test]
"""

import sys
from collections.abc import Callable
from functools import cache, partial

import numpy as np
import tiktoken
from openai import AuthenticationError, OpenAI

from eval.reader.reader import Read, ReaderError, load_api_key, make_reader
from eval.reference.common import as_notes, list_sessions, message_lines, run
from eval.runner.questions import Question

VERSION = "raw-search"
EMBEDDING_MODEL = "text-embedding-3-small"
MAX_TOKENS = 8000  # the model takes at most 8,191
CHATS_RETURNED = 10

# embed(texts) returns one vector per text, and the number of tokens embedded.
Embed = Callable[[list[str]], tuple[list[list[float]], int]]


@cache
def encoding() -> tiktoken.Encoding:
    return tiktoken.get_encoding("cl100k_base")


def cut(text: str) -> str:
    """The text's first 8,000 tokens. Text such as <|endoftext|> counts as plain text."""
    tokens = encoding().encode_ordinary(text)
    return text if len(tokens) <= MAX_TOKENS else encoding().decode(tokens[:MAX_TOKENS])


def make_embed(client: OpenAI) -> Embed:
    def embed(texts: list[str]) -> tuple[list[list[float]], int]:
        try:
            reply = client.embeddings.create(
                model=EMBEDDING_MODEL, input=texts, encoding_format="float"
            )
        except AuthenticationError:
            # OpenAI's own message quotes part of the key.
            raise ReaderError("OpenAI refused the API key") from None
        in_order = sorted(reply.data, key=lambda item: item.index)
        return [item.embedding for item in in_order], reply.usage.prompt_tokens

    return embed


def cosine_similarities(vectors: list[list[float]], to: list[float]) -> list[float]:
    matrix, target = np.array(vectors), np.array(to)
    lengths = np.linalg.norm(matrix, axis=1) * np.linalg.norm(target)
    return (matrix @ target / lengths).tolist()


def answer_question(question: Question, embed: Embed, read: Read) -> dict:
    """Finds the chats and answers. Returns the line for the results file."""
    texts = ["\n".join(message_lines(chat)) for chat in question.chats]
    vectors, tokens = embed([cut(text) for text in [*texts, question.text]])
    if len(vectors) != len(texts) + 1:
        raise ValueError(f"expected {len(texts) + 1} embeddings, got {len(vectors)}")

    similarities = cosine_similarities(vectors[:-1], vectors[-1])
    # The sort keeps equally similar chats in time order.
    best = sorted(range(len(texts)), key=lambda i: -similarities[i])[:CHATS_RETURNED]

    oldest_first = [question.chats[i] for i in sorted(best)]
    answer, reader = read(question.text, question.date, as_notes(oldest_first))
    return {
        "question_id": question.question_id,
        "hypothesis": answer,
        "version": VERSION,
        "question_date": question.date,
        "sessions": list_sessions(question),
        "retrieved": [
            {"label": question.chats[i].label, "similarity": similarities[i]} for i in best
        ],
        "reader": reader,
        "embedding": {"model": EMBEDDING_MODEL, "input_tokens": tokens},
    }


def make_answer() -> Callable[[Question], dict]:
    embed = make_embed(OpenAI(api_key=load_api_key(), max_retries=3))
    return partial(answer_question, embed=embed, read=make_reader())


def main(argv: list[str] | None = None) -> int:
    return run("eval.reference.raw_search", VERSION, 12, make_answer, argv)


if __name__ == "__main__":
    sys.exit(main())
