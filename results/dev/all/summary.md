# Summary of all

- Questions: 100, each read three times from the same notes
- Judge: gpt-6-luna

## Accuracy

A question's score is the share of its three reads judged right. Accuracy is the average of
these scores. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy | Read 1 | Read 2 | Read 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | **1.000** | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | **0.667** | 0.667 | 0.667 | 0.667 |
| single-session-assistant | 11 | **0.727** | 0.727 | 0.727 | 0.727 |
| multi-session | 26 | **0.603** | 0.577 | 0.654 | 0.577 |
| temporal-reasoning | 27 | **0.716** | 0.667 | 0.778 | 0.704 |
| knowledge-update | 16 | **0.750** | 0.750 | 0.750 | 0.750 |
| **Overall** | 100 | **0.730** | 0.710 | 0.760 | 0.720 |
| **Unanswerable questions** | 6 | **0.778** | 0.833 | 0.667 | 0.833 |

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
| temporal-reasoning | 26 | 0.8846 (23) | 0.8462 (22) | 0.9231 (24) |
| knowledge-update | 15 | 1.0 (15) | 0.4 (6) | 1.0 (15) |
| **Overall** | 94 | 0.9681 (91) | 0.8404 (79) | 0.9787 (92) |

## Notes per question

When the question is asked. Total, active and faded are averages.

| Kind | Questions | Total | Active | Faded | Most faded | Questions with any faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 656.2 | 0.0 | 0 | 0 |
| single-session-preference | 6 | 665.3 | 660.8 | 0.0 | 0 | 0 |
| single-session-assistant | 11 | 653.4 | 650.2 | 0.0 | 0 | 0 |
| multi-session | 26 | 638.2 | 634.6 | 0.0 | 0 | 0 |
| temporal-reasoning | 27 | 639.7 | 545.5 | 90.9 | 697 | 8 |
| knowledge-update | 16 | 674.5 | 494.8 | 176.2 | 464 | 10 |
| **Overall** | 100 | 650.9 | 594.5 | 52.7 | 697 | 18 |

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
| temporal-reasoning | 26 | 0.115 (3) | 7 of 50 |
| knowledge-update | 15 | 0.000 (0) | 0 of 15 |
| **Overall** | 94 | 0.043 (4) | 8 of 153 |

| Kind | Questions | Old value forgotten | Evidence messages |
| --- | ---: | ---: | ---: |
| knowledge-update | 15 | 0.600 (9) | 9 of 14 |

## Stale evidence

For the answerable knowledge-update questions: how many have an evidence message in an evidence
chat before the latest one, which holds the old value, and the share, and in brackets the number,
where a note from such a message is among the notes returned (spec section 12.3).

| Kind | Questions | With an old value | Stale evidence returned |
| --- | ---: | ---: | ---: |
| knowledge-update | 15 | 14 | 0.333 (5) |

## Consolidation

The labels, over all the questions (spec section 8.3). A label is skipped when an earlier label
hid one of its notes, or when the new note was already merged into a more similar one.

| Relation | Received | Applied | Skipped | Why skipped |
| --- | ---: | ---: | ---: | ---: |
| SAME | 167 | 163 | 4 | older note not active: 4 |
| UPDATES | 212 | 206 | 6 | older note not active: 6 |
| REMOVES | 1 | 1 | 0 |  |

Notes per question when the question is asked, on average, by what hid them:

| Kind | Questions | Total | Active | Merged | Superseded | Removed | Faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 656.2 | 2.5 | 2.3 | 0.0 | 0.0 |
| single-session-preference | 6 | 665.3 | 660.8 | 2.3 | 2.2 | 0.0 | 0.0 |
| single-session-assistant | 11 | 653.4 | 650.2 | 1.4 | 1.8 | 0.0 | 0.0 |
| multi-session | 26 | 638.2 | 634.6 | 1.3 | 2.3 | 0.0 | 0.0 |
| temporal-reasoning | 27 | 639.7 | 545.5 | 1.5 | 1.8 | 0.0 | 90.9 |
| knowledge-update | 16 | 674.5 | 494.8 | 1.5 | 2.1 | 0.0 | 176.2 |
| **Overall** | 100 | 650.9 | 594.5 | 1.6 | 2.1 | 0.0 | 52.7 |

The similarity of the two notes of each label that was applied:

| Relation | Applied | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME | 163 | 0.643 | 0.838 | 0.968 |
| UPDATES | 206 | 0.683 | 0.802 | 0.915 |
| REMOVES | 1 | 0.713 | 0.713 | 0.713 |

## Reinforcement

|  | Touches | Per question | Strength added | Per question | Share of strength |
| --- | ---: | ---: | ---: | ---: | ---: |
| By search | 40,076 | 400.8 | 3,950.2 | 39.5 | 0.981 |
| By repeat | 157 | 1.6 | 76.8 | 0.8 | 0.019 |

How similar the search touches were to the message that made them:

| Similarity | Touches | Share |
| --- | ---: | ---: |
| 0.3 to 0.4 | 32,008 | 0.799 |
| 0.4 to 0.5 | 6,664 | 0.166 |
| 0.5 to 0.6 | 1,212 | 0.030 |
| 0.6 to 0.7 | 174 | 0.004 |
| 0.7 to 0.8 | 16 | 0.000 |
| 0.8 to 0.9 | 2 | 0.000 |

## Reader tokens, read 1

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 144,332 | 1,443.3 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 4,680 | 46.8 |
| of which reasoning | 1,286 | 12.9 |
