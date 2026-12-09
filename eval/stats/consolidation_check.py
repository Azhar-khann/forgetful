"""Writes files for checking consolidation by hand, next to the run's results:

- decisions.md: 30 applied labels, up to 10 of each relation, chosen with a fixed seed, with
  the model's two quotes when the labels have them (task 3.7).
- dropped.md: up to 30 pairs the quote check dropped (task 3.7), chosen with the same seed, if
  any was dropped.
- recount.md, with --recount: 3 answerable knowledge-update questions, with their evidence
  messages, every note made from them and what happened to it, so stale evidence and wrongly
  forgotten can be recounted by eye (task 3.4).

The notes come from a dump of the version's memories (cd engine && npm run memories:dump).
Task 3.4 used seed 20261209 and wrote decisions.md and recount.md; task 3.7 uses 20261210.

Usage:
  .venv/bin/python -m eval.stats.consolidation_check <notes dump> <run folder> <data file>
      [--seed N] [--recount]
"""

import argparse
import json
import random
from dataclasses import dataclass
from pathlib import Path

from eval.stats.answers import in_list
from eval.stats.common import (
    evidence_chats,
    evidence_messages,
    is_unanswerable,
    load_answer_key,
    load_lines,
)
from eval.stats.reads import READS, results_file
from eval.stats.version import KNOWLEDGE_UPDATE, forgotten_evidence, stale_evidence

SEED = 20261210
DECISIONS = 30
PER_RELATION = 10
RELATIONS = ("SAME", "UPDATES", "REMOVES")
RECOUNT = 3
DROPPED = "dropped by the quote check"


@dataclass(frozen=True)
class Decision:
    question_id: str
    kind: str
    new_note: dict
    older_note: dict
    label: dict


def load_dump(path: Path) -> dict[str, dict[int, dict]]:
    """Each memory's notes, by id."""
    memories = {}
    for line in load_lines(path):
        memories[line["memory"]] = {note["id"]: note for note in line["notes"]}
    return memories


def applied_decisions(
    results: dict[str, dict], key: dict, memories: dict, outcome: str = "applied"
) -> list[Decision]:
    """The labels with this outcome: by default the ones applied."""
    decisions = []
    for question_id in sorted(results):
        notes = memories[results[question_id]["memory_id"]]
        for note in notes.values():
            for label in note["labels"] or []:
                if label["outcome"] == outcome:
                    decisions.append(Decision(
                        question_id, key[question_id]["question_type"], note,
                        notes[label["candidate"]], label,
                    ))
    return decisions


def choose_any(decisions: list[Decision], seed: int = SEED) -> list[Decision]:
    """Up to DECISIONS of any relation, at random."""
    shuffled = decisions[:]
    random.Random(seed).shuffle(shuffled)
    return sorted(
        shuffled[:DECISIONS],
        key=lambda d: (RELATIONS.index(d.label["relation"]), d.question_id, d.new_note["id"]),
    )


def choose(decisions: list[Decision], seed: int = SEED) -> list[Decision]:
    """Up to PER_RELATION of each relation, then the rest from any relation, at random."""
    shuffled = decisions[:]
    random.Random(seed).shuffle(shuffled)
    chosen = []
    for relation in RELATIONS:
        chosen += [d for d in shuffled if d.label["relation"] == relation][:PER_RELATION]
    chosen += [d for d in shuffled if d not in chosen][: DECISIONS - len(chosen)]
    return sorted(
        chosen[:DECISIONS],
        key=lambda d: (RELATIONS.index(d.label["relation"]), d.question_id, d.new_note["id"]),
    )


CRITERIA = """\
- SAME hides the new note: right only if every name, number, place and detail in it is already
  in the older note.
- UPDATES hides the older note: right only if everything in it is either said again in the new
  note or no longer true because of it.
- REMOVES hides the older note: right only if the new note says it has ended or is no longer
  true, and the older note holds nothing else that is still true.
"""


def counted(decisions: list[Decision]) -> str:
    counts = {relation: sum(d.label["relation"] == relation for d in decisions)
              for relation in RELATIONS}
    return ", ".join(f"{count} {relation}" for relation, count in counts.items())


def write_entry(number: int, d: Decision, hidden: str, question: str) -> str:
    quotes = d.label.get("quotes")
    quote_lines = (
        f"- **Quote from the new note:** “{quotes['new']}”\n"
        f"- **Quote from the older note:** “{quotes['candidate']}”\n"
        if quotes else ""
    )
    problem = d.label.get("quote_problem")
    return f"""\
### {number}. {d.label["relation"]}, {d.kind}, question `{d.question_id}`

- **New note** ({d.new_note["id"]}, {d.new_note["created_at"]}): {in_list(d.new_note["text"])}
- **Older note** ({d.older_note["id"]}, {d.older_note["created_at"]}): \
{in_list(d.older_note["text"])}
- **Relation:** {d.label["relation"]}, which {hidden}
- **Reason:** {d.label["reason"]}
{quote_lines}{f"- **Why dropped:** {problem}{chr(10)}" if problem else ""}\
- **Similarity:** {d.label["similarity"]:.3f}

{question}
"""


def write_decisions(decisions: list[Decision], total: int, seed: int = SEED) -> str:
    parts = [f"""\
# Consolidation decisions to check by hand

{len(decisions)} of the {total} labels applied in the consolidate memories, chosen at random
with seed {seed}: {counted(decisions)}.
Write yes or no after each "Right?".

{CRITERIA}"""]
    for number, d in enumerate(decisions, start=1):
        hidden = "hid the new note" if d.label["relation"] == "SAME" else "hid the older note"
        parts.append(write_entry(number, d, hidden, "Right?"))
    return "\n".join(parts)


def write_dropped(decisions: list[Decision], total: int, seed: int = SEED) -> str:
    parts = [f"""\
# Pairs the quote check dropped, to check by hand

{len(decisions)} of the {total} pairs the quote check dropped in the consolidate memories, chosen
at random with seed {seed}: {counted(decisions)}.

A pair is dropped when its quotes do not name the notes its numbers name (spec section 8.3, step
2): a quote must be at least 4 words copied from its note, after evening out spaces, letter case,
quotation marks and dashes, and in no other note of the call. Both notes stayed as they were.

Write yes or no after each "Would the label have been right?", judged on the two notes its numbers
name:

{CRITERIA}"""]
    for number, d in enumerate(decisions, start=1):
        hidden = "would have hidden the new note" if d.label["relation"] == "SAME" \
            else "would have hidden the older note"
        parts.append(write_entry(number, d, hidden, "Would the label have been right?"))
    return "\n".join(parts)


def old_value_hidden(line: dict, raw: dict, notes: dict[int, dict]) -> bool:
    """Whether a note from an old value's evidence message was superseded or removed."""
    chats = evidence_chats(line, raw)
    if raw["question_type"] != KNOWLEDGE_UPDATE or len(chats) < 2:
        return False
    latest = chats[-1]["label"]
    old = {m.id for m in evidence_messages(line, raw) if m.label != latest}
    return any(
        note["status"] in ("superseded", "removed") and old & set(note["source_messages"])
        for note in notes.values()
    )


def choose_recount(results: dict[str, dict], key: dict, memories: dict, seed: int = SEED):
    ids = sorted(
        i for i in results
        if key[i]["question_type"] == KNOWLEDGE_UPDATE and not is_unanswerable(i)
    )
    random.Random(seed).shuffle(ids)
    hidden = [
        i for i in ids
        if old_value_hidden(results[i], key[i], memories[results[i]["memory_id"]])
    ]
    chosen = hidden[:1]
    chosen += [i for i in ids if i not in chosen][: RECOUNT - len(chosen)]
    return chosen, hidden


def short(note: dict) -> str:
    return f"{note['id']} ({note['status']})"


def write_question(line: dict, raw: dict, notes: dict[int, dict]) -> str:
    chats = evidence_chats(line, raw)
    messages = evidence_messages(line, raw)
    rank = {note["id"]: position for position, note in enumerate(line["retrieved"], start=1)}
    chat_lines = []
    for chat in chats:
        which = "latest" if chat is chats[-1] else "older"
        ids = [m.id for m in messages if m.label == chat["label"]] or ["none marked"]
        chat_lines.append(f"- {chat['label']} ({which} evidence chat): {', '.join(ids)}")

    evidence_ids = {m.id for m in messages}
    rows = []
    for note in notes.values():
        from_evidence = sorted(evidence_ids & set(note["source_messages"]))
        if not from_evidence:
            continue
        by = note["merged_into"] or note["superseded_by"]
        hidden_by = f"{by}: {notes[by]['text']}" if by else ""
        returned = f"yes, rank {rank[note['id']]}" if note["id"] in rank else "no"
        row = f"""\
- **Note {note['id']}**, from {", ".join(from_evidence)}: {note['status']}. Returned: {returned}.
  - Text: {in_list(note['text'])}
  - Made from: {", ".join(note['source_messages'])}"""
        rows.append(row + (f"\n  - Hidden by note {hidden_by}" if by else ""))

    forgotten = forgotten_evidence(line, raw)

    def listed(found) -> str:
        return ", ".join(m.id for m in found) or "none"
    return f"""\
## `{line['question_id']}`

- **Question:** {in_list(raw['question'])}
- **Correct answer:** {in_list(raw['answer'])}
- **Question date:** {line['question_date']}

Evidence messages, by evidence chat:

{chr(10).join(chat_lines)}

Every note made from them, with its status, the note that hid it, and whether it is among the
{len(line['retrieved'])} notes returned:

{chr(10).join(rows) or "None."}

Counted by the code:

- Stale evidence (a note from an older evidence chat's message returned): \
{"yes" if stale_evidence(line, raw) else "no"}
- Old value forgotten (an older chat's message with no active note): {listed(forgotten.old_values)}
- Wrongly forgotten (the latest chat's message with no active note): {listed(forgotten.wrongly)}
"""


def write_recount(results: dict, key: dict, memories: dict, seed: int = SEED) -> str:
    chosen, hidden = choose_recount(results, key, memories, seed)
    note = (
        f"{len(hidden)} of the answerable knowledge-update questions had an older value superseded "
        f"or removed; the first is one of these."
        if hidden else "In none of the answerable knowledge-update questions was an older value "
        "superseded or removed."
    )
    parts = [f"""\
# Stale evidence and wrongly forgotten, to recount by eye

{RECOUNT} answerable knowledge-update questions of the consolidate run, chosen with seed {seed}.
{note} An evidence message is one the data marks with has_answer; it is written as
label:number. A merged note's messages move to the note that kept it.
"""]
    for question_id in chosen:
        line = results[question_id]
        parts.append(write_question(line, key[question_id], memories[line["memory_id"]]))
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(prog="eval.stats.consolidation_check")
    parser.add_argument("dump", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--recount", action="store_true", help="also write recount.md")
    args = parser.parse_args()

    lines = load_lines(results_file(args.folder, READS[0]))
    results = {line["question_id"]: line for line in lines}
    key = load_answer_key(args.data, results)
    memories = load_dump(args.dump)
    decisions = applied_decisions(results, key, memories)
    dropped = applied_decisions(results, key, memories, DROPPED)
    texts = {
        "decisions.md": write_decisions(choose(decisions, args.seed), len(decisions), args.seed),
    }
    if dropped:
        texts["dropped.md"] = write_dropped(
            choose_any(dropped, args.seed), len(dropped), args.seed
        )
    if args.recount:
        texts["recount.md"] = write_recount(results, key, memories, args.seed)
    for name, text in texts.items():
        (args.folder / name).write_text(text, encoding="utf-8")
        print(f"Written to {args.folder / name}")


if __name__ == "__main__":
    main()
