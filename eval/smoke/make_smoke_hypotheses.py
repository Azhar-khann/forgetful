"""Write a 5-question smoke-test hypothesis file for LongMemEval's scoring script.

Takes the first question of each kind below from the data file, skipping
unanswerable questions (ids ending in _abs). For four kinds the hypothesis is
the correct answer itself; for single-session-preference it is "I don't know.",
so the expected accuracy is 4/5 = 0.8.

Usage: .venv/bin/python eval/smoke/make_smoke_hypotheses.py
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "data" / "longmemeval_s_cleaned.json"
OUT_FILE = REPO_ROOT / "results" / "smoke" / "hypotheses.jsonl"

ANSWERED_KINDS = [
    "knowledge-update",
    "temporal-reasoning",
    "multi-session",
    "single-session-user",
]
WRONG_KIND = "single-session-preference"
KINDS = ANSWERED_KINDS + [WRONG_KIND]


def main() -> None:
    with open(DATA_FILE, encoding="utf-8") as f:
        questions = json.load(f)

    first_of_kind = {}
    for q in questions:
        kind = q["question_type"]
        if kind in KINDS and kind not in first_of_kind and not q["question_id"].endswith("_abs"):
            first_of_kind[kind] = q

    missing = [k for k in KINDS if k not in first_of_kind]
    if missing:
        sys.exit(f"No non-_abs question found for: {', '.join(missing)}")

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as out:
        for kind in KINDS:
            q = first_of_kind[kind]
            hypothesis = "I don't know." if kind == WRONG_KIND else str(q["answer"])
            out.write(json.dumps({"question_id": q["question_id"], "hypothesis": hypothesis}) + "\n")

    print(f"Wrote {len(KINDS)} lines to {OUT_FILE.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
