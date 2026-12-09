# Summary of consolidate

- Questions: 100, each read three times from the same notes
- Judge: gpt-6-luna

## Accuracy

A question's score is the share of its three reads judged right. Accuracy is the average of
these scores. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy | Read 1 | Read 2 | Read 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | **1.000** | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | **0.944** | 1.000 | 1.000 | 0.833 |
| single-session-assistant | 11 | **0.727** | 0.727 | 0.727 | 0.727 |
| multi-session | 26 | **0.641** | 0.692 | 0.692 | 0.538 |
| temporal-reasoning | 27 | **0.802** | 0.852 | 0.778 | 0.778 |
| knowledge-update | 16 | **0.917** | 0.938 | 0.938 | 0.875 |
| **Overall** | 100 | **0.807** | 0.840 | 0.820 | 0.760 |
| **Unanswerable questions** | 6 | **0.889** | 1.000 | 1.000 | 0.667 |

## Evidence found

For the answerable questions: the share, and in brackets the number, where

- by message: at least one returned note came from an evidence message
- every session: for each evidence session that has evidence messages, at least one returned
  note came from one of them
- by session: at least one returned note came from an evidence session (the old measure)

| Kind | Questions | By message | Every session | By session |
| --- | ---: | ---: | ---: | ---: |
| single-session-user | 13 | 1.0 (13) | 1.0 (13) | 1.0 (13) |
| single-session-preference | 6 | 1.0 (6) | 1.0 (6) | 1.0 (6) |
| single-session-assistant | 11 | 1.0 (11) | 1.0 (11) | 1.0 (11) |
| multi-session | 23 | 1.0 (23) | 0.913 (21) | 1.0 (23) |
| temporal-reasoning | 26 | 0.9615 (25) | 0.9615 (25) | 1.0 (26) |
| knowledge-update | 15 | 1.0 (15) | 1.0 (15) | 1.0 (15) |
| **Overall** | 94 | 0.9894 (93) | 0.9681 (91) | 1.0 (94) |

## Notes per question

When the question is asked. Total, active and faded are averages.

| Kind | Questions | Total | Active | Faded | Most faded | Questions with any faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 657.2 | 0.0 | 0 | 0 |
| single-session-preference | 6 | 665.3 | 660.2 | 0.0 | 0 | 0 |
| single-session-assistant | 11 | 653.4 | 650.8 | 0.0 | 0 | 0 |
| multi-session | 26 | 638.2 | 634.5 | 0.0 | 0 | 0 |
| temporal-reasoning | 27 | 639.7 | 635.8 | 0.0 | 0 | 0 |
| knowledge-update | 16 | 674.5 | 670.6 | 0.0 | 0 | 0 |
| **Overall** | 100 | 650.9 | 647.1 | 0.0 | 0 | 0 |

## Forgotten evidence

For the answerable questions: the share, and in brackets the number, where an evidence message
that produced at least one note has no active note left when the question is asked. And how
many of the evidence messages with notes that is. On knowledge-update questions, the messages of
every evidence chat but the latest hold an old value, which is meant to be forgotten, so they are
counted on their own (spec section 12.3).

| Kind | Questions | Wrongly forgotten | Evidence messages |
| --- | ---: | ---: | ---: |
| single-session-user | 13 | 0.000 (0) | 0 of 14 |
| single-session-preference | 6 | 0.000 (0) | 0 of 8 |
| single-session-assistant | 11 | 0.000 (0) | 0 of 11 |
| multi-session | 23 | 0.043 (1) | 1 of 55 |
| temporal-reasoning | 26 | 0.000 (0) | 0 of 50 |
| knowledge-update | 15 | 0.000 (0) | 0 of 15 |
| **Overall** | 94 | 0.011 (1) | 1 of 153 |

| Kind | Questions | Old value forgotten | Evidence messages |
| --- | ---: | ---: | ---: |
| knowledge-update | 15 | 0.000 (0) | 0 of 14 |

## Stale evidence

For the answerable knowledge-update questions: how many have an evidence message in an evidence
chat before the latest one, which holds the old value, and the share, and in brackets the number,
where a note from such a message is among the notes returned (spec section 12.3).

| Kind | Questions | With an old value | Stale evidence returned |
| --- | ---: | ---: | ---: |
| knowledge-update | 15 | 14 | 0.933 (14) |

## Consolidation

The labels, over all the questions (spec section 8.3). A label is skipped when an earlier label
hid one of its notes, or when the new note was already merged into a more similar one.

| Relation | Received | Applied | Skipped | Why skipped |
| --- | ---: | ---: | ---: | ---: |
| SAME | 154 | 147 | 7 | merged into a more similar note: 4; older note not active: 3 |
| UPDATES | 237 | 232 | 5 | older note not active: 5 |
| REMOVES | 0 | 0 | 0 |  |

Notes per question when the question is asked, on average, by what hid them:

| Kind | Questions | Total | Active | Merged | Superseded | Removed | Faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 657.2 | 1.7 | 2.1 | 0.0 | 0.0 |
| single-session-preference | 6 | 665.3 | 660.2 | 2.3 | 2.8 | 0.0 | 0.0 |
| single-session-assistant | 11 | 653.4 | 650.8 | 0.6 | 1.9 | 0.0 | 0.0 |
| multi-session | 26 | 638.2 | 634.5 | 1.3 | 2.4 | 0.0 | 0.0 |
| temporal-reasoning | 27 | 639.7 | 635.8 | 1.6 | 2.4 | 0.0 | 0.0 |
| knowledge-update | 16 | 674.5 | 670.6 | 1.6 | 2.3 | 0.0 | 0.0 |
| **Overall** | 100 | 650.9 | 647.1 | 1.5 | 2.3 | 0.0 | 0.0 |

The similarity of the two notes of each label that was applied:

| Relation | Applied | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME | 147 | 0.646 | 0.857 | 0.981 |
| UPDATES | 232 | 0.681 | 0.806 | 0.899 |
| REMOVES | 0 | nan | nan | nan |

## Reader tokens, read 1

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 145,145 | 1,451.5 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 4,673 | 46.7 |
| of which reasoning | 1,251 | 12.5 |
