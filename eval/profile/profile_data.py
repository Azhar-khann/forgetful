"""Profile the LongMemEval-S data file (build plan task 0.2).

Reads data/longmemeval_s_cleaned.json and writes:
  results/profile/per_question.csv  one row per question
  results/profile/summary.md        statistics per question kind, repeated
                                    chats across questions, session id prefixes

Token counts use tiktoken's o200k_base encoding (an estimate). Each chat is
identified by a sha256 hash of its messages' role and content only, which is
what the memory service will receive; its tokens are counted once and reused.
Makes no API calls.

Usage: .venv/bin/python eval/profile/profile_data.py
"""

import csv
import hashlib
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import tiktoken

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "data" / "longmemeval_s_cleaned.json"
OUT_DIR = REPO_ROOT / "results" / "profile"
CSV_FILE = OUT_DIR / "per_question.csv"
SUMMARY_FILE = OUT_DIR / "summary.md"

TS_FORMAT = "%Y/%m/%d (%a) %H:%M"
EVIDENCE_PREFIX = "answer_"

# Order used in spec section 4. Any other kind found in the data is added after these.
KIND_ORDER = [
    "knowledge-update",
    "temporal-reasoning",
    "multi-session",
    "single-session-user",
    "single-session-assistant",
    "single-session-preference",
]

COLUMNS = [
    "question_id",
    "question_type",
    "chats",
    "messages",
    "tokens",
    "first_chat",
    "last_chat",
    "span_days",
    "chat_days",
    "gap_days",
    "chats_after_question",
    "evidence_chats",
    "evidence_after_question",
    "dates_in_order",
    "same_time_chats",
]

NUMBER_COLUMNS = [
    "chats",
    "messages",
    "tokens",
    "span_days",
    "chat_days",
    "gap_days",
    "chats_after_question",
    "evidence_chats",
    "evidence_after_question",
    "same_time_chats",
]


def parse_ts(question_id: str, value: str) -> datetime:
    try:
        return datetime.strptime(value, TS_FORMAT)
    except (ValueError, TypeError):
        sys.exit(f"Question {question_id}: cannot parse timestamp {value!r} with format {TS_FORMAT!r}")


def chat_hash(chat: list[dict]) -> str:
    """sha256 of the chat's (role, content) pairs; has_answer and any other key are ignored."""
    pairs = [[m["role"], m["content"]] for m in chat]
    text = json.dumps(pairs, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def days_between(later: datetime, earlier: datetime) -> float:
    # "+ 0.0" turns -0.0 into 0.0 so the CSV never shows "-0.0".
    return round((later - earlier).total_seconds() / 86400, 1) + 0.0


def profile_question(q: dict, enc, token_cache: dict, questions_of_chat: dict) -> dict:
    qid = q["question_id"]
    sessions = q["haystack_sessions"]
    date_strings = q["haystack_dates"]
    session_ids = q["haystack_session_ids"]

    if not (len(sessions) == len(date_strings) == len(session_ids)):
        sys.exit(
            f"Question {qid}: haystack_sessions, haystack_dates and haystack_session_ids "
            f"have different lengths ({len(sessions)}, {len(date_strings)}, {len(session_ids)})"
        )

    times = [parse_ts(qid, s) for s in date_strings]
    question_time = parse_ts(qid, q["question_date"])

    tokens = 0
    for chat in sessions:
        h = chat_hash(chat)
        if h not in token_cache:
            token_cache[h] = sum(len(enc.encode_ordinary(m["content"])) for m in chat)
        tokens += token_cache[h]
        questions_of_chat[h].add(qid)

    first_i = min(range(len(times)), key=lambda i: times[i])
    last_i = max(range(len(times)), key=lambda i: times[i])

    evidence_after = 0
    for eid in q["answer_session_ids"]:
        n = session_ids.count(eid)
        if n != 1:
            sys.exit(f"Question {qid}: evidence id {eid!r} appears {n} times in haystack_session_ids, expected 1")
        if times[session_ids.index(eid)] > question_time:
            evidence_after += 1

    return {
        "question_id": qid,
        "question_type": q["question_type"],
        "chats": len(sessions),
        "messages": sum(len(chat) for chat in sessions),
        "tokens": tokens,
        "first_chat": date_strings[first_i],
        "last_chat": date_strings[last_i],
        "span_days": days_between(times[last_i], times[first_i]),
        "chat_days": len({t.date() for t in times}),
        "gap_days": days_between(question_time, times[last_i]),
        "chats_after_question": sum(1 for t in times if t > question_time),
        "evidence_chats": len(q["answer_session_ids"]),
        "evidence_after_question": evidence_after,
        "dates_in_order": all(a <= b for a, b in zip(times, times[1:])),
        "same_time_chats": len(times) - len(set(times)),
    }


def fmt(x: float) -> str:
    """Thousands separators, at most 2 decimals, trailing zeros dropped."""
    s = f"{x:,.2f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def md_table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("|" + "|".join(["---"] + ["---:"] * (len(header) - 1)) + "|")
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return lines


def build_summary(rows: list[dict], questions: list[dict], token_cache: dict, questions_of_chat: dict) -> str:
    found_kinds = {r["question_type"] for r in rows}
    kinds = [k for k in KIND_ORDER if k in found_kinds] + sorted(found_kinds - set(KIND_ORDER))
    groups = [("all", rows)] + [(k, [r for r in rows if r["question_type"] == k]) for k in kinds]

    out = [
        "# LongMemEval-S data profile",
        "",
        f"Source: `data/{DATA_FILE.name}`, {len(rows)} questions. "
        "Written by `eval/profile/profile_data.py`; per-question figures are in `per_question.csv`.",
        "Tokens are counted with tiktoken's o200k_base encoding (an estimate).",
        "",
        "## a. Per-question figures",
        "",
        "Statistics are computed from the values as written in `per_question.csv` "
        "(day figures rounded to 1 decimal).",
    ]
    for col in NUMBER_COLUMNS:
        table_rows = []
        for name, group in groups:
            values = [r[col] for r in group]
            table_rows.append(
                [
                    name,
                    str(len(values)),
                    fmt(min(values)),
                    fmt(statistics.median(values)),
                    fmt(statistics.mean(values)),
                    fmt(max(values)),
                ]
            )
        out += ["", f"### {col}", ""]
        out += md_table(["kind", "n", "min", "median", "mean", "max"], table_rows)

    out += ["", "## b. Questions meeting each condition", ""]
    table_rows = []
    for name, group in groups:
        table_rows.append(
            [
                name,
                str(len(group)),
                str(sum(1 for r in group if r["chat_days"] == 1)),
                str(sum(1 for r in group if r["chats_after_question"] > 0)),
                str(sum(1 for r in group if r["evidence_after_question"] > 0)),
                str(sum(1 for r in group if not r["dates_in_order"])),
                str(sum(1 for r in group if r["same_time_chats"] > 0)),
            ]
        )
    out += md_table(
        [
            "kind",
            "n",
            "chat_days = 1",
            "chats_after_question > 0",
            "evidence_after_question > 0",
            "dates_in_order = false",
            "same_time_chats > 0",
        ],
        table_rows,
    )

    total_chats = sum(r["chats"] for r in rows)
    question_counts = [len(qids) for qids in questions_of_chat.values()]
    out += [
        "",
        "## c. Chats repeated across questions",
        "",
        "A chat is identified by a sha256 hash of its messages' role and content only "
        "(`has_answer` and any other key ignored). \"Appears in\" counts distinct questions, "
        "so a chat repeated within one question counts once for that question.",
        "",
    ]
    out += md_table(
        ["measure", "value"],
        [
            ["total chats across all questions", fmt(total_chats)],
            ["distinct chats", fmt(len(token_cache))],
            ["distinct chats appearing in 2 or more questions", fmt(sum(1 for n in question_counts if n >= 2))],
            ["largest number of questions one chat appears in", fmt(max(question_counts))],
            ["total tokens over all chats", fmt(sum(r["tokens"] for r in rows))],
            ["total tokens over distinct chats only", fmt(sum(token_cache.values()))],
        ],
    )

    evidence_ids = [eid for q in questions for eid in q["answer_session_ids"]]
    other_ids = []
    for q in questions:
        evidence = set(q["answer_session_ids"])
        other_ids += [sid for sid in q["haystack_session_ids"] if sid not in evidence]
    out += [
        "",
        "## d. Session ids",
        "",
        "Non-evidence ids are counted per position in `haystack_session_ids`, "
        "so an id listed twice in one question counts twice.",
        "",
    ]
    out += md_table(
        ["ids", "count", f"starting with `{EVIDENCE_PREFIX}`"],
        [
            [
                "evidence (all ids in answer_session_ids)",
                fmt(len(evidence_ids)),
                fmt(sum(1 for s in evidence_ids if s.startswith(EVIDENCE_PREFIX))),
            ],
            [
                "non-evidence (in haystack_session_ids)",
                fmt(len(other_ids)),
                fmt(sum(1 for s in other_ids if s.startswith(EVIDENCE_PREFIX))),
            ],
        ],
    )
    return "\n".join(out) + "\n"


def main() -> None:
    with open(DATA_FILE, encoding="utf-8") as f:
        questions = json.load(f)

    enc = tiktoken.get_encoding("o200k_base")
    token_cache: dict[str, int] = {}
    questions_of_chat: dict[str, set] = defaultdict(set)
    rows = [profile_question(q, enc, token_cache, questions_of_chat) for q in questions]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(CSV_FILE, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        for r in rows:
            writer.writerow(
                [("true" if r[c] else "false") if c == "dates_in_order" else r[c] for c in COLUMNS]
            )

    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        f.write(build_summary(rows, questions, token_cache, questions_of_chat))

    print(f"Wrote {len(rows)} rows to {CSV_FILE.relative_to(REPO_ROOT)}")
    print(f"Wrote {SUMMARY_FILE.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
