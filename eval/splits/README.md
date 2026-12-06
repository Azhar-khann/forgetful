# Development and test split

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

The data has 47 pairs, each of exactly two questions of the same kind:
29 pairs of an `_abs` question and the question with the same id without
`_abs`, and 18 pairs of two answerable questions. No question is in more than one
pair. The script stops if any of this differs.

`_abs` questions without a partner (no other question shares their
evidence chats): `e5ba910e_abs` (multi-session). Each is a unit on its own.

| question_type | _abs pairs | answerable pairs | total | in dev | in test |
|---|---:|---:|---:|---:|---:|
| knowledge-update | 6 | 2 | 8 | 1 | 7 |
| temporal-reasoning | 6 | 16 | 22 | 4 | 18 |
| multi-session | 11 | 0 | 11 | 3 | 8 |
| single-session-user | 6 | 0 | 6 | 1 | 5 |
| single-session-assistant | 0 | 0 | 0 | 0 | 0 |
| single-session-preference | 0 | 0 | 0 | 0 | 0 |
| **total** | **29** | **18** | **47** | **9** | **38** |

## How it was made

Made by `eval/splits/make_split.py` from `data/longmemeval_s_cleaned.json`.
It reads `question_id` and `question_type`, and `answer_session_ids`,
`haystack_session_ids` and `haystack_sessions` only to find the pairs.

1. Each question goes into one group: its `question_type`, and whether it is
   answerable or unanswerable. A question is unanswerable if its
   `question_id` ends with `_abs`. The script stops if any group size differs
   from the expected table, or if the pairs differ from the ones above.
2. One `random.Random(2026)` object makes every random choice. The kinds are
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

- Seed: 2026
- Date: 2026-12-06
- Python: 3.12.6

## Counts

| question_type | dev answerable | dev unanswerable | dev total | test answerable | test unanswerable | test total |
|---|---:|---:|---:|---:|---:|---:|
| knowledge-update | 15 | 1 | 16 | 57 | 5 | 62 |
| temporal-reasoning | 26 | 1 | 27 | 101 | 5 | 106 |
| multi-session | 23 | 3 | 26 | 98 | 9 | 107 |
| single-session-user | 13 | 1 | 14 | 51 | 5 | 56 |
| single-session-assistant | 11 | 0 | 11 | 45 | 0 | 45 |
| single-session-preference | 6 | 0 | 6 | 24 | 0 | 24 |
| **total** | **94** | **6** | **100** | **376** | **24** | **400** |

## The committed files are the official split

`dev.txt` and `test.txt` as committed are the official split. Python does not
promise that `random.sample` and `random.shuffle` pick the same way from the
same seed in every version, so running the script with a different Python
version may produce a different split. Do not regenerate them; use the
committed files.
