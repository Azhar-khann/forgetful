"""Make the fixed development and test split (build plan task 0.3, spec section 12.1).

Reads data/longmemeval_s_cleaned.json and writes:
  eval/splits/dev.txt     100 development question ids, one per line, sorted
  eval/splits/test.txt    400 test question ids, one per line, sorted
  eval/splits/README.md   how the split was made, the pairs and the counts per kind

Groups questions by question_type and answerable/unanswerable (a question is
unanswerable if its question_id ends with "_abs"). Uses answer_session_ids,
haystack_session_ids and haystack_sessions only to find pairs: two questions
that share an evidence chat. A pair always goes into the same set. Every random
choice comes from one random.Random(2026). Makes no API calls.

Usage: .venv/bin/python eval/splits/make_split.py
"""

import hashlib
import json
import platform
import random
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "data" / "longmemeval_s_cleaned.json"
OUT_DIR = REPO_ROOT / "eval" / "splits"
DEV_FILE = OUT_DIR / "dev.txt"
TEST_FILE = OUT_DIR / "test.txt"
README_FILE = OUT_DIR / "README.md"

SEED = 2026
ABS_SUFFIX = "_abs"

# Order of the kinds when drawing. Changing it changes the split.
KIND_ORDER = [
    "knowledge-update",
    "temporal-reasoning",
    "multi-session",
    "single-session-user",
    "single-session-assistant",
    "single-session-preference",
]

# (answerable, unanswerable) questions per kind in the data. Must match exactly.
EXPECTED_SIZES = {
    "knowledge-update": (72, 6),
    "temporal-reasoning": (127, 6),
    "multi-session": (121, 12),
    "single-session-user": (64, 6),
    "single-session-assistant": (56, 0),
    "single-session-preference": (30, 0),
}

# (answerable, unanswerable) questions per kind drawn for development.
DEV_SIZES = {
    "knowledge-update": (15, 1),
    "temporal-reasoning": (26, 1),
    "multi-session": (23, 3),
    "single-session-user": (13, 1),
    "single-session-assistant": (11, 0),
    "single-session-preference": (6, 0),
}

TOTAL = 500
DEV_TOTAL = (94, 6)
TEST_TOTAL = (376, 24)

# Pairs of questions sharing an evidence chat (spec section 12.1). Must match exactly.
EXPECTED_PAIRS = 47
EXPECTED_ABS_PAIRS = 29
EXPECTED_ANSWERABLE_PAIRS = {"temporal-reasoning": 16, "knowledge-update": 2}

Groups = dict[tuple[str, bool], list[str]]
Pair = tuple[str, str]


def group_key_label(kind: str, unanswerable: bool) -> str:
    return f"{kind} {'unanswerable' if unanswerable else 'answerable'}"


def chat_hash(chat: list[dict]) -> str:
    """sha256 of the chat's (role, content) pairs; has_answer and any other key are ignored.

    Same as chat_hash in eval/profile/profile_data.py (copied, because that
    module imports tiktoken and this script uses only the standard library).
    """
    pairs = [[m["role"], m["content"]] for m in chat]
    text = json.dumps(pairs, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load() -> tuple[Groups, dict[str, str], list[Pair]]:
    """Return the groups, each question's kind, and the sorted list of pairs (a, b) with a < b."""
    with open(DATA_FILE, encoding="utf-8") as f:
        questions = json.load(f)

    groups: Groups = {(kind, unans): [] for kind in KIND_ORDER for unans in (False, True)}
    kind_of: dict[str, str] = {}
    owners: dict[str, set[str]] = defaultdict(set)  # evidence chat hash -> question ids
    for q in questions:
        qid = q["question_id"]
        kind = q["question_type"]
        if qid in kind_of:
            sys.exit(f"Question id {qid!r} appears more than once in {DATA_FILE.name}")
        if kind not in EXPECTED_SIZES:
            sys.exit(f"Question {qid}: unexpected question_type {kind!r}")
        kind_of[qid] = kind
        groups[(kind, qid.endswith(ABS_SUFFIX))].append(qid)

        session_ids = q["haystack_session_ids"]
        for eid in set(q["answer_session_ids"]):
            n = session_ids.count(eid)
            if n != 1:
                sys.exit(f"Question {qid}: evidence id {eid!r} appears {n} times in haystack_session_ids, expected 1")
            owners[chat_hash(q["haystack_sessions"][session_ids.index(eid)])].add(qid)

    wrong = []
    for kind in KIND_ORDER:
        for unans in (False, True):
            expected = EXPECTED_SIZES[kind][unans]
            found = len(groups[(kind, unans)])
            if found != expected:
                wrong.append(f"  {group_key_label(kind, unans)}: expected {expected}, found {found}")
    if wrong:
        sys.exit("Group sizes in the data differ from the expected table:\n" + "\n".join(wrong))
    if len(kind_of) != TOTAL:
        sys.exit(f"Expected {TOTAL} questions, found {len(kind_of)}")

    pairs: set[Pair] = set()
    for members in owners.values():
        m = sorted(members)
        pairs.update((a, b) for i, a in enumerate(m) for b in m[i + 1 :])
    return groups, kind_of, sorted(pairs)


def is_abs_pair(pair: Pair) -> bool:
    a, b = pair
    return b == a + ABS_SUFFIX


def check_pairs(pairs: list[Pair], kind_of: dict[str, str]) -> dict[str, str]:
    """Stop unless the pairs are exactly the expected ones; return each paired question's partner."""
    abs_pairs, answerable_pairs, odd = [], [], []
    for a, b in pairs:
        if kind_of[a] != kind_of[b]:
            odd.append(f"{a} ({kind_of[a]}) + {b} ({kind_of[b]}): different kinds")
        elif is_abs_pair((a, b)):
            abs_pairs.append((a, b))
        elif not a.endswith(ABS_SUFFIX) and not b.endswith(ABS_SUFFIX):
            answerable_pairs.append((a, b))
        else:
            odd.append(f"{a} + {b}: an _abs question with a question other than its own id without _abs")
    in_pairs = Counter(q for pair in pairs for q in pair)
    in_several = sorted(q for q, n in in_pairs.items() if n > 1)
    answerable_by_kind = dict(Counter(kind_of[a] for a, _ in answerable_pairs))

    problems = list(odd)
    if len(pairs) != EXPECTED_PAIRS:
        problems.append(f"{len(pairs)} pairs, expected {EXPECTED_PAIRS}")
    if len(abs_pairs) != EXPECTED_ABS_PAIRS:
        problems.append(f"{len(abs_pairs)} _abs pairs, expected {EXPECTED_ABS_PAIRS}")
    if answerable_by_kind != EXPECTED_ANSWERABLE_PAIRS:
        problems.append(f"answerable pairs by kind {answerable_by_kind}, expected {EXPECTED_ANSWERABLE_PAIRS}")
    if in_several:
        problems.append(f"questions in more than one pair: {in_several}")
    if problems:
        found = [f"  {a} + {b} ({kind_of[a]}, {kind_of[b]})" for a, b in pairs]
        sys.exit(
            "Pairs of questions sharing an evidence chat differ from the expected ones:\n"
            + "\n".join(f"  {p}" for p in problems)
            + f"\nFound {len(pairs)} pairs ({len(abs_pairs)} _abs, {len(answerable_pairs)} answerable):\n"
            + "\n".join(found)
        )

    partner: dict[str, str] = {}
    for a, b in pairs:
        partner[a] = b
        partner[b] = a
    return partner


def draw(groups: Groups, partner: dict[str, str]) -> tuple[list[str], list[str]]:
    rng = random.Random(SEED)
    dev: list[str] = []
    test: list[str] = []
    for kind in KIND_ORDER:
        dev_answerable, dev_unanswerable = DEV_SIZES[kind]
        kind_dev: list[str] = []
        kind_test: list[str] = []

        # a. Unanswerable: draw the _abs questions; each brings its partner along.
        abs_ids = sorted(groups[(kind, True)])
        picked = set(rng.sample(abs_ids, dev_unanswerable))
        for qid in abs_ids:
            unit = [qid, partner[qid]] if qid in partner else [qid]
            (kind_dev if qid in picked else kind_test).extend(unit)
        partners_in_dev = sum(1 for qid in kind_dev if not qid.endswith(ABS_SUFFIX))
        free = dev_answerable - partners_in_dev
        if free < 0:
            sys.exit(f"{kind}: {partners_in_dev} partners of _abs questions exceed {dev_answerable} answerable places")

        # b. Answerable: shuffle the units still unplaced and fill the free places.
        placed = set(kind_dev) | set(kind_test)
        remaining = {qid for qid in groups[(kind, False)] if qid not in placed}
        units: set[tuple[str, ...]] = set()
        for qid in remaining:
            if qid in partner:
                other = partner[qid]
                if other not in remaining:
                    sys.exit(f"{kind}: {qid}'s partner {other} is not among the unplaced answerable questions")
                units.add(tuple(sorted((qid, other))))
            else:
                units.add((qid,))
        ordered = sorted(units)
        rng.shuffle(ordered)
        for unit in ordered:
            if len(unit) <= free:
                kind_dev.extend(unit)
                free -= len(unit)
            else:
                kind_test.extend(unit)
        if free:
            sys.exit(f"{kind}: {free} answerable development places left unfilled")

        dev.extend(kind_dev)
        test.extend(kind_test)
    return sorted(dev), sorted(test)


def count(ids: list[str], groups: Groups) -> dict[tuple[str, bool], int]:
    id_set = set(ids)
    return {key: len(id_set.intersection(members)) for key, members in groups.items()}


def check(dev: list[str], test: list[str], groups: Groups, pairs: list[Pair]) -> None:
    errors = []
    dev_set, test_set = set(dev), set(test)
    all_ids = {qid for members in groups.values() for qid in members}

    if len(dev_set) != len(dev):
        errors.append("dev list has repeated ids")
    if len(test_set) != len(test):
        errors.append("test list has repeated ids")
    overlap = dev_set & test_set
    if overlap:
        errors.append(f"{len(overlap)} ids are in both sets, e.g. {sorted(overlap)[:5]}")
    if dev_set | test_set != all_ids:
        errors.append(f"the two sets hold {len(dev_set | test_set)} ids, expected all {len(all_ids)}")

    dev_counts = count(dev, groups)
    test_counts = count(test, groups)
    for kind in KIND_ORDER:
        for unans in (False, True):
            key = (kind, unans)
            want_dev = DEV_SIZES[kind][unans]
            want_test = EXPECTED_SIZES[kind][unans] - want_dev
            if dev_counts[key] != want_dev:
                errors.append(f"dev {group_key_label(kind, unans)}: {dev_counts[key]}, expected {want_dev}")
            if test_counts[key] != want_test:
                errors.append(f"test {group_key_label(kind, unans)}: {test_counts[key]}, expected {want_test}")

    for name, counts, want in (("dev", dev_counts, DEV_TOTAL), ("test", test_counts, TEST_TOTAL)):
        got = (
            sum(n for (_, unans), n in counts.items() if not unans),
            sum(n for (_, unans), n in counts.items() if unans),
        )
        if got != want:
            errors.append(f"{name} totals (answerable, unanswerable) = {got}, expected {want}")

    split_pairs = [(a, b) for a, b in pairs if (a in dev_set) != (b in dev_set)]
    if split_pairs:
        errors.append(f"{len(split_pairs)} pairs are split between the sets: {split_pairs}")

    if errors:
        sys.exit("Split checks failed, nothing written:\n" + "\n".join(f"  {e}" for e in errors))


def write_ids(path: Path, ids: list[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(ids) + "\n")


def count_table(dev: list[str], test: list[str], groups: Groups) -> str:
    dev_counts = count(dev, groups)
    test_counts = count(test, groups)
    lines = [
        "| question_type | dev answerable | dev unanswerable | dev total "
        "| test answerable | test unanswerable | test total |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    totals = [0] * 6
    for kind in KIND_ORDER:
        da, du = dev_counts[(kind, False)], dev_counts[(kind, True)]
        ta, tu = test_counts[(kind, False)], test_counts[(kind, True)]
        row = [da, du, da + du, ta, tu, ta + tu]
        totals = [t + r for t, r in zip(totals, row)]
        lines.append(f"| {kind} | " + " | ".join(str(n) for n in row) + " |")
    lines.append("| **total** | " + " | ".join(f"**{n}**" for n in totals) + " |")
    return "\n".join(lines)


def pair_counts(pairs: list[Pair], kind_of: dict[str, str], dev: list[str]) -> dict[str, list[int]]:
    """Per kind: [_abs pairs, answerable pairs, total, in dev, in test]."""
    dev_set = set(dev)
    counts = {kind: [0] * 5 for kind in KIND_ORDER}
    for pair in pairs:
        row = counts[kind_of[pair[0]]]
        row[0 if is_abs_pair(pair) else 1] += 1
        row[2] += 1
        row[3 if pair[0] in dev_set else 4] += 1
    return counts


def pair_table(counts: dict[str, list[int]]) -> str:
    lines = [
        "| question_type | _abs pairs | answerable pairs | total | in dev | in test |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    totals = [0] * 5
    for kind in KIND_ORDER:
        row = counts[kind]
        totals = [t + r for t, r in zip(totals, row)]
        lines.append(f"| {kind} | " + " | ".join(str(n) for n in row) + " |")
    lines.append("| **total** | " + " | ".join(f"**{n}**" for n in totals) + " |")
    return "\n".join(lines)


def write_readme(
    dev: list[str], test: list[str], groups: Groups, kind_of: dict[str, str], pairs: list[Pair]
) -> None:
    paired = {q for pair in pairs for q in pair}
    unpaired_abs = sorted(q for q in kind_of if q.endswith(ABS_SUFFIX) and q not in paired)
    n_abs_pairs = sum(1 for pair in pairs if is_abs_pair(pair))
    unpaired_note = ""
    if unpaired_abs:
        listed = ", ".join(f"`{q}` ({kind_of[q]})" for q in unpaired_abs)
        unpaired_note = (
            f"\n`_abs` questions without a partner (no other question shares their\n"
            f"evidence chats): {listed}. Each is a unit on its own.\n"
        )

    text = f"""# Development and test split

`dev.txt` holds the 100 development questions and `test.txt` the 400 test
questions of LongMemEval-S (spec section 12.1, build plan task 0.3). Settings
are tuned on the development questions only; test questions are used only
after settings are frozen.

## Pairs: questions that share an evidence chat

Questions that share an evidence chat always go into the same set (spec
section 12.1). Otherwise tuning on a development question would mean reading
the evidence for a test question.

A question's evidence chats are the chats whose id is in its
`answer_session_ids`. Each is hashed as in `eval/profile/profile_data.py`:
sha256 of its messages' role and content only. Two questions that have an
evidence chat with the same hash form a pair.

The data has {len(pairs)} pairs, each of exactly two questions of the same kind:
{n_abs_pairs} pairs of an `_abs` question and the question with the same id without
`_abs`, and {len(pairs) - n_abs_pairs} pairs of two answerable questions. No question is in more than one
pair. The script stops if any of this differs.
{unpaired_note}
{pair_table(pair_counts(pairs, kind_of, dev))}

## How it was made

Made by `eval/splits/make_split.py` from `data/longmemeval_s_cleaned.json`.
It reads `question_id` and `question_type`, and `answer_session_ids`,
`haystack_session_ids` and `haystack_sessions` only to find the pairs.

1. Each question goes into one group: its `question_type`, and whether it is
   answerable or unanswerable. A question is unanswerable if its
   `question_id` ends with `_abs`. The script stops if any group size differs
   from the expected table, or if the pairs differ from the ones above.
2. One `random.Random({SEED})` object makes every random choice. The kinds are
   taken in this order: knowledge-update, temporal-reasoning, multi-session,
   single-session-user, single-session-assistant, single-session-preference.
   For each kind:
   1. Unanswerable: the kind's `_abs` ids are sorted alphabetically and
      `sample(ids, k)` picks the kind's unanswerable development count. Each
      picked `_abs` question goes to development with its partner, which
      takes one of the kind's answerable development places. Every `_abs`
      question not picked goes to test with its partner.
   2. Answerable: the kind's answerable questions not yet placed form units.
      A pair of two answerable questions is one unit; every other question is
      a unit on its own. The ids within a unit are sorted, the units are
      sorted by their first id, then `shuffle` on the same object reorders
      them. In that order each unit goes to development if it fits in the
      answerable development places still free, otherwise to test. Once the
      kind's development count is reached, the rest go to test.
3. Before writing, the script checks that no id is in both sets, that the two
   sets together hold all 500 ids, that every count matches the table below,
   and that no pair is split between the two sets.
4. Each file lists one `question_id` per line, sorted alphabetically, with a
   newline at the end.

- Seed: {SEED}
- Date: {date.today().isoformat()}
- Python: {platform.python_version()}

## Counts

{count_table(dev, test, groups)}

## The committed files are the official split

`dev.txt` and `test.txt` as committed are the official split. Python does not
promise that `random.sample` and `random.shuffle` pick the same way from the
same seed in every version, so running the script with a different Python
version may produce a different split. Do not regenerate them; use the
committed files.
"""
    with open(README_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main() -> None:
    groups, kind_of, pairs = load()
    partner = check_pairs(pairs, kind_of)
    dev, test = draw(groups, partner)
    check(dev, test, groups, pairs)

    write_ids(DEV_FILE, dev)
    write_ids(TEST_FILE, test)
    write_readme(dev, test, groups, kind_of, pairs)

    dev_set = set(dev)
    in_dev = sum(1 for a, _ in pairs if a in dev_set)
    print(f"Found {len(pairs)} pairs sharing an evidence chat: {in_dev} in dev, {len(pairs) - in_dev} in test")
    print(f"Wrote {len(dev)} ids to {DEV_FILE.relative_to(REPO_ROOT)}")
    print(f"Wrote {len(test)} ids to {TEST_FILE.relative_to(REPO_ROOT)}")
    print(f"Wrote {README_FILE.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
