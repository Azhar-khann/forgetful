"""Summarises one version's run (task 2.5): accuracy over its three reads, evidence found,
the size of the memories, the evidence forgotten, and what was reinforced."""

from dataclasses import dataclass

import numpy as np

from eval.stats.common import (
    EvidenceMessage,
    best_position,
    evidence_chats,
    evidence_messages,
    is_unanswerable,
    table,
)
from eval.stats.reads import READS, VersionRun, kinds_and_overall, mean, number
from eval.stats.summary import TOKEN_COUNTS, evidence_section, token_section


KNOWLEDGE_UPDATE = "knowledge-update"


@dataclass(frozen=True)
class Evidence:
    """A question's evidence messages, by what forgetting one means (spec section 12.3)."""

    wrongly: list[EvidenceMessage]
    old_values: list[EvidenceMessage]


def split_evidence(messages: list[EvidenceMessage], line: dict, raw: dict) -> Evidence:
    """On knowledge-update questions, the messages of every evidence chat but the latest hold
    an old value. Every other message would be wrongly forgotten."""
    if raw["question_type"] != KNOWLEDGE_UPDATE:
        return Evidence(messages, [])
    latest = evidence_chats(line, raw)[-1]["label"]
    return Evidence(
        wrongly=[m for m in messages if m.label == latest],
        old_values=[m for m in messages if m.label != latest],
    )


def evidence_with_notes(line: dict, raw: dict) -> Evidence:
    """The evidence messages that produced at least one note."""
    return split_evidence([m for m in evidence_messages(line, raw) if m.has_note], line, raw)


def forgotten_evidence(line: dict, raw: dict) -> Evidence:
    """The evidence messages that produced at least one note but have no active note left when
    the question is asked."""
    active = {
        f"{label}:{n}"
        for label, numbers in line["memory"]["active_messages"].items()
        for n in numbers
    }
    had_notes = [m for m in evidence_messages(line, raw) if m.has_note]
    return split_evidence([m for m in had_notes if m.id not in active], line, raw)


def hidden_notes(line: dict) -> list[dict]:
    """The notes consolidation hid, each with the note that hid it, from the stats (spec section
    11). None in a version without consolidation, or in a file from before task 3.6."""
    return line["memory"].get("hidden_notes", [])


def replaced_messages(line: dict, messages: list[EvidenceMessage]) -> list[EvidenceMessage]:
    """Of these messages, the ones with a note superseded by a note that is still active: replaced
    by an update. UPDATES does not hand the hidden note's messages to the new note, so such a
    message has no active note even when the new note repeats what the question needs (spec
    section 12.3)."""
    replaced = {
        message
        for note in hidden_notes(line)
        if note["status"] == "superseded" and note["hidden_by"]["status"] == "active"
        for message in note["source_messages"]
    }
    return [m for m in messages if m.id in replaced]


def split_wrongly(line: dict, forgotten: Evidence) -> tuple[list, list]:
    """The wrongly forgotten messages in two: no note left, and replaced by an update."""
    replaced = replaced_messages(line, forgotten.wrongly)
    return [m for m in forgotten.wrongly if m not in replaced], replaced


def old_value_messages(line: dict, raw: dict) -> list[EvidenceMessage]:
    """On a knowledge-update question, the evidence messages of every evidence chat but the
    latest: the ones that hold an old value. None on any other question."""
    return split_evidence(evidence_messages(line, raw), line, raw).old_values


def stale_evidence(line: dict, raw: dict) -> bool:
    """Whether a note from an old value's evidence message is among the notes returned (spec
    section 12.3)."""
    old = {message.id for message in old_value_messages(line, raw)}
    return bool(old) and best_position(line, "source_messages", old) is not None


def old_value_replaced(line: dict, raw: dict) -> bool:
    """Whether a note from an old value's evidence message was superseded or removed by a note from
    an evidence message of the latest evidence chat: consolidation hid the old value with the new
    one (spec section 12.3). Counted by note, so it sees what stale evidence cannot."""
    old = {message.id for message in old_value_messages(line, raw)}
    if not old:
        return False
    latest = evidence_chats(line, raw)[-1]["label"]
    new = {m.id for m in evidence_messages(line, raw) if m.label == latest}
    return any(
        note["status"] in ("superseded", "removed")
        and old & set(note["source_messages"])
        and new & set(note["hidden_by"]["source_messages"])
        for note in hidden_notes(line)
    )


def stale_questions(results: dict[str, dict], key: dict[str, dict]) -> list[str]:
    """The answerable knowledge-update questions, in order of id."""
    return sorted(
        i for i in results
        if key[i]["question_type"] == KNOWLEDGE_UPDATE and not is_unanswerable(i)
    )


def accuracy_section(run: VersionRun, key: dict[str, dict]) -> str:
    groups = kinds_and_overall(run, key)
    groups["**Unanswerable questions**"] = [i for i in sorted(run.results) if is_unanswerable(i)]
    rows = [
        [
            label,
            len(ids),
            f"**{number(mean([run.score(i) for i in ids]))}**",
            *(number(mean([read.correct[i] for i in ids])) for read in run.verdicts),
        ]
        for label, ids in groups.items()
    ]
    headings = [f"Read {position}" for position in range(1, len(READS) + 1)]
    return f"""\
## Accuracy

A question's score is the share of its three reads judged right. Accuracy is the average of
these scores. The unanswerable questions also count in their own kind.

{table(["Kind", "Questions", "Accuracy", *headings], rows)}
"""


def notes_section(run: VersionRun, key: dict[str, dict]) -> str:
    rows = []
    for label, ids in kinds_and_overall(run, key).items():
        counts = [run.results[i]["memory"]["notes"] for i in ids]
        faded = [count["faded"] for count in counts]
        rows.append([
            label,
            len(ids),
            f"{mean([count['total'] for count in counts]):.1f}",
            f"{mean([count['active'] for count in counts]):.1f}",
            f"{mean(faded):.1f}",
            f"{max(faded, default=0)}",
            sum(value > 0 for value in faded),
        ])
    headings = ["Total", "Active", "Faded", "Most faded", "Questions with any faded"]
    return f"""\
## Notes per question

When the question is asked. Total, active and faded are averages.

{table(["Kind", "Questions", *headings], rows)}
"""


def questions_with(forgotten: list[list]) -> str:
    """The share, and in brackets the number, of the questions with any of these messages.
    `forgotten` holds each question's messages."""
    questions = [bool(messages) for messages in forgotten]
    return f"{number(mean(questions))} ({sum(questions)})"


def forgotten_row(label: str, ids: list[str], forgotten: list[list], evidence: list[list]) -> list:
    """`forgotten` and `evidence` hold each question's messages."""
    return [
        label,
        len(ids),
        questions_with(forgotten),
        f"{sum(map(len, forgotten))} of {sum(map(len, evidence))}",
    ]


def replaced_list(run: VersionRun, key: dict[str, dict]) -> str:
    """Each wrongly forgotten message replaced by an update, with the notes involved, to be
    checked by hand (spec section 12.3)."""
    rows = []
    for i in sorted(run.results):
        line = run.results[i]
        if is_unanswerable(i):
            continue
        _, replaced = split_wrongly(line, forgotten_evidence(line, key[i]))
        for message in replaced:
            for note in hidden_notes(line):
                if note["status"] == "superseded" and message.id in note["source_messages"]:
                    by = note["hidden_by"]
                    rows.append(
                        f"- `{i}`, {message.id}: note {note['id']} superseded by note "
                        f"{by['id']}, made from {', '.join(by['source_messages'])}"
                    )
    return "\n".join(rows) or "None."


def forgotten_section(run: VersionRun, key: dict[str, dict]) -> str:
    wrongly, old_values = [], []
    for label, ids in kinds_and_overall(run, key).items():
        ids = [i for i in ids if not is_unanswerable(i)]
        forgotten = [forgotten_evidence(run.results[i], key[i]) for i in ids]
        evidence = [evidence_with_notes(run.results[i], key[i]) for i in ids]
        split = [split_wrongly(run.results[i], f) for i, f in zip(ids, forgotten, strict=True)]
        row = forgotten_row(label, ids, [f.wrongly for f in forgotten], [e.wrongly for e in evidence])
        wrongly.append([
            *row[:3],
            questions_with([no_note for no_note, _ in split]),
            questions_with([replaced for _, replaced in split]),
            row[3],
        ])
        if label == KNOWLEDGE_UPDATE:
            old_values.append(forgotten_row(
                label, ids, [f.old_values for f in forgotten], [e.old_values for e in evidence]
            ))
    headings = ["Kind", "Questions", "Wrongly forgotten", "No note left", "Replaced by an update",
                "Evidence messages"]
    return f"""\
## Forgotten evidence

For the answerable questions: the share, and in brackets the number, where an evidence message
that produced at least one note has no active note left when the question is asked. And how
many of the evidence messages with notes that is. On knowledge-update questions, the messages of
every evidence chat but the latest hold an old value, which is meant to be forgotten, so they are
counted on their own (spec section 12.3).

A wrongly forgotten message is replaced by an update when one of its notes was superseded by a
note that is still active, and otherwise has no note left. A question can count in both.

{table(headings, wrongly)}

The messages replaced by an update:

{replaced_list(run, key)}

{table(["Kind", "Questions", "Old value forgotten", "Evidence messages"], old_values)}
"""


def stale_section(run: VersionRun, key: dict[str, dict]) -> str:
    ids = stale_questions(run.results, key)
    with_old = [i for i in ids if old_value_messages(run.results[i], key[i])]
    stale = [i for i in ids if stale_evidence(run.results[i], key[i])]
    replaced = [i for i in ids if old_value_replaced(run.results[i], key[i])]

    def share(found: list[str]) -> str:
        return f"{number(mean([i in found for i in ids]))} ({len(found)})"

    row = [KNOWLEDGE_UPDATE, len(ids), len(with_old), share(stale), share(replaced)]
    headings = ["Kind", "Questions", "With an old value", "Stale evidence returned",
                "Old value replaced"]
    return f"""\
## Stale evidence

For the answerable knowledge-update questions: how many have an evidence message in an evidence
chat before the latest one, which holds the old value, and the share, and in brackets the number,
where a note from such a message is among the notes returned. And the share where consolidation
hid such a note with a note from an evidence message of the latest evidence chat: the old value
replaced, counted by note (spec section 12.3).

{table(headings, [row])}

- Old value replaced: {", ".join(f"`{i}`" for i in replaced) or "none"}
"""


RELATIONS = ("SAME", "UPDATES", "REMOVES")
HIDDEN = ("merged", "superseded", "removed", "faded")


def consolidation_section(run: VersionRun, key: dict[str, dict]) -> str:
    """Empty if no question got a consolidation label."""
    stats = [line["memory"].get("consolidation") for line in run.results.values()]
    if not any(s and sum(s[relation]["received"] for relation in RELATIONS) for s in stats):
        return ""

    label_rows, similarity_rows = [], []
    for relation in RELATIONS:
        of = [s[relation] for s in stats if s]
        because: dict[str, int] = {}
        for counts in of:
            for why, count in counts["skipped_because"].items():
                because[why] = because.get(why, 0) + count
        # Files from before task 3.6 have no dropped pairs.
        label_rows.append([
            relation,
            *(
                f"{sum(counts.get(field, 0) for counts in of):,}"
                for field in ("received", "dropped", "applied", "skipped")
            ),
            "; ".join(f"{why}: {count}" for why, count in sorted(because.items())) or "",
        ])
        similarities = [value for counts in of for value in counts["applied_similarities"]]
        low, middle, high = (
            np.percentile(similarities, [10, 50, 90]) if similarities else (np.nan,) * 3
        )
        similarity_rows.append([relation, len(similarities), *map(number, (low, middle, high))])

    hidden_rows = []
    for label, ids in kinds_and_overall(run, key).items():
        counts = [run.results[i]["memory"]["notes"] for i in ids]
        fields = ("total", "active", *HIDDEN)
        averages = [mean([count[field] for count in counts]) for field in fields]
        hidden_rows.append([label, len(ids), *(f"{value:.1f}" for value in averages)])

    received = sum(s[relation]["received"] for s in stats if s for relation in RELATIONS)
    dropped = sum(s[relation].get("dropped", 0) for s in stats if s for relation in RELATIONS)
    return f"""\
## Consolidation

The pairs the model listed, over all the questions (spec section 8.3). A pair is dropped when its
quotes do not name the notes its numbers name. A label is skipped when an earlier label hid one of
its notes, or when the new note was already merged into a more similar one.

Pairs dropped: {dropped:,} of {received:,} ({number(dropped / received)}).

{table(["Relation", "Received", "Dropped", "Applied", "Skipped", "Why skipped"], label_rows)}

Notes per question when the question is asked, on average, by what hid them:

{table(["Kind", "Questions", "Total", "Active", *(s.capitalize() for s in HIDDEN)], hidden_rows)}

The similarity of the two notes of each label that was applied:

{table(["Relation", "Applied", "10th percentile", "Median", "90th percentile"], similarity_rows)}
"""


def reinforcement_section(run: VersionRun) -> str:
    """Empty if nothing was reinforced."""
    stats = [line["memory"]["reinforcement"] for line in run.results.values()]
    touches = {by: sum(s[by]["touches"] for s in stats) for by in ("search", "repeat")}
    added = {by: sum(s[by]["strength_added"] for s in stats) for by in ("search", "repeat")}
    if not sum(touches.values()):
        return ""
    rows = [
        [
            f"By {by}",
            f"{touches[by]:,}",
            f"{touches[by] / len(stats):,.1f}",
            f"{added[by]:,.1f}",
            f"{added[by] / len(stats):,.1f}",
            number(added[by] / sum(added.values())),
        ]
        for by in ("search", "repeat")
    ]
    bands: dict[str, int] = {}
    for s in stats:
        for band, count in s["search"]["similarity_bands"].items():
            bands[band] = bands.get(band, 0) + count
    band_rows = [
        [f"{float(band):.1f} to {float(band) + 0.1:.1f}", f"{bands[band]:,}",
         number(bands[band] / touches["search"])]
        for band in sorted(bands, key=float)
    ]
    headings = ["Touches", "Per question", "Strength added", "Per question", "Share of strength"]
    return f"""\
## Reinforcement

{table(["", *headings], rows)}

How similar the search touches were to the message that made them:

{table(["Similarity", "Touches", "Share"], band_rows)}
"""


def summarise_version(run: VersionRun, key: dict[str, dict]) -> str:
    sections = [
        f"""\
# Summary of {run.version}

- Questions: {len(run.results)}, each read three times from the same notes
- Judge: {run.verdicts[0].judge}
""",
        accuracy_section(run, key),
        evidence_section(run.results, key),
        notes_section(run, key),
        forgotten_section(run, key),
        stale_section(run, key),
        consolidation_section(run, key),
        reinforcement_section(run),
        token_section(
            "Reader tokens, read 1",
            {
                label: [line["reader"][field] for line in run.results.values()]
                for field, label in TOKEN_COUNTS.items()
            },
        ),
    ]
    return "\n".join(section for section in sections if section)
