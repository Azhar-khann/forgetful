"""Shared by the scoring scripts: reading the files, accuracy and evidence.

Scoring may read the answer key. The runner may not.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# The order in which eval/longmemeval/print_qa_metrics.py lists the kinds.
KINDS = [
    "single-session-user",
    "single-session-preference",
    "single-session-assistant",
    "multi-session",
    "temporal-reasoning",
    "knowledge-update",
]


@dataclass(frozen=True)
class Verdicts:
    """One judge's verdict on each answer."""

    judge: str
    correct: dict[str, bool]  # by question id


@dataclass(frozen=True)
class EvidenceMessage:
    """A message marked has_answer in the data (spec section 12.3)."""

    id: str  # "<label>:<number>", as in a note's source_messages
    label: str  # its session's label
    role: str
    content: str
    has_note: bool  # whether it produced at least one note


@dataclass(frozen=True)
class Accuracy:
    """The numbers print_qa_metrics.py prints, each with the number of questions."""

    per_kind: dict[str, tuple[float, int]]
    task_averaged: float
    overall: tuple[float, int]
    abstention: tuple[float, int]


def is_unanswerable(question_id: str) -> bool:
    return "_abs" in question_id


def load_lines(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load_results(path: Path) -> dict[str, dict]:
    """The results file's lines, by question id."""
    lines = load_lines(path)
    results = {line["question_id"]: line for line in lines}
    if len(results) != len(lines):
        raise ValueError(f"{path} has the same question more than once")
    return results


def load_verdicts(path: Path, results: dict[str, dict]) -> Verdicts:
    """A judge's eval-results file. It must judge exactly the answers in the results file."""
    lines = load_results(path)
    if {i: line["hypothesis"] for i, line in lines.items()} != {
        i: line["hypothesis"] for i, line in results.items()
    }:
        raise ValueError(f"{path} does not judge the same answers as the results file")
    judges = {line["autoeval_label"]["model"] for line in lines.values()}
    if len(judges) != 1:
        raise ValueError(f"{path} holds verdicts from {len(judges)} judges: {sorted(judges)}")
    correct = {i: bool(line["autoeval_label"]["label"]) for i, line in lines.items()}
    return Verdicts(judges.pop(), correct)


def load_answer_key(data_file: Path, results: dict[str, dict]) -> dict[str, dict]:
    """The benchmark's entry for each question in the results file, by question id."""
    with open(data_file, encoding="utf-8") as f:
        return {raw["question_id"]: raw for raw in json.load(f) if raw["question_id"] in results}


def accuracy(correct: dict[str, bool], key: dict[str, dict]) -> Accuracy:
    """Computed as in eval/longmemeval/print_qa_metrics.py, but for any judge."""
    per_kind = {kind: [] for kind in KINDS}
    abstention = []
    for question_id, is_correct in correct.items():
        per_kind[key[question_id]["question_type"]].append(1 if is_correct else 0)
        if is_unanswerable(question_id):
            abstention.append(1 if is_correct else 0)
    everything = [value for values in per_kind.values() for value in values]
    return Accuracy(
        per_kind={kind: (share(values), len(values)) for kind, values in per_kind.items()},
        # The mean of the kinds' means before they are rounded.
        task_averaged=share([_mean(values) for values in per_kind.values()]),
        overall=(share(everything), len(everything)),
        abstention=(share(abstention), len(abstention)),
    )


def _mean(values: list) -> float:
    return float(np.mean(values)) if values else float("nan")


def share(values: list) -> float:
    """The mean, rounded as in print_qa_metrics.py."""
    return round(_mean(values), 4)


def evidence_chats(line: dict, raw: dict) -> list[dict]:
    """The question's evidence chats, as listed in its results line."""
    return [chat for chat in line["sessions"] if chat["session_id"] in raw["answer_session_ids"]]


def evidence_messages(line: dict, raw: dict) -> list[EvidenceMessage]:
    """The question's evidence messages, in time order. They are all in its evidence chats."""
    turns = dict(zip(raw["haystack_session_ids"], raw["haystack_sessions"], strict=True))
    return [
        EvidenceMessage(
            id=f"{chat['label']}:{number}",
            label=chat["label"],
            role=turn["role"],
            content=turn["content"],
            has_note=number in chat["messages_with_notes"],
        )
        for chat in evidence_chats(line, raw)
        for number, turn in enumerate(turns[chat["session_id"]], start=1)
        if turn.get("has_answer") is True
    ]


def has_search(line: dict) -> bool:
    """False for full-history, where nothing is searched."""
    return "retrieved" in line


def has_notes(line: dict) -> bool:
    """False for raw-search and full-history, which use whole chats in place of notes."""
    return all("messages_with_notes" in chat for chat in line["sessions"])


def best_position(line: dict, field: str, wanted: set[str]) -> int | None:
    """The position, from 1, of the first returned note with a wanted value in this field."""
    for position, note in enumerate(line["retrieved"], start=1):
        if wanted & set(note[field]):
            return position
    return None


def best_chat_position(line: dict, raw: dict) -> int | None:
    """The position of the first returned note that came from an evidence chat or, for
    raw-search, of the first returned chat that is one."""
    labels = {chat["label"] for chat in evidence_chats(line, raw)}
    if has_notes(line):
        return best_position(line, "source_sessions", labels)
    for position, chat in enumerate(line["retrieved"], start=1):
        if chat["label"] in labels:
            return position
    return None


def best_message_position(line: dict, raw: dict) -> int | None:
    """The position of the first returned note that came from an evidence message."""
    return best_position(
        line, "source_messages", {message.id for message in evidence_messages(line, raw)}
    )


def every_session_found(line: dict, raw: dict) -> bool:
    """Whether each evidence chat that has evidence messages had a note from one of them
    returned."""
    by_session = {}
    for message in evidence_messages(line, raw):
        by_session.setdefault(message.label, set()).add(message.id)
    return all(
        best_position(line, "source_messages", ids) is not None for ids in by_session.values()
    )


def table(header: list[str], rows: list[list]) -> str:
    """A markdown table. Every column but the first is aligned to the right."""
    lines = [header, ["---"] + ["---:"] * (len(header) - 1), *rows]
    return "\n".join("| " + " | ".join(str(cell) for cell in line) + " |" for line in lines)
