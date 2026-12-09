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
| multi-session | 26 | **0.564** | 0.577 | 0.538 | 0.577 |
| temporal-reasoning | 27 | **0.741** | 0.778 | 0.741 | 0.704 |
| knowledge-update | 16 | **0.771** | 0.750 | 0.750 | 0.812 |
| **Overall** | 100 | **0.730** | 0.740 | 0.720 | 0.730 |
| **Unanswerable questions** | 6 | **0.833** | 0.833 | 0.833 | 0.833 |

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
| multi-session | 23 | 1.0 (23) | 0.9565 (22) | 1.0 (23) |
| temporal-reasoning | 26 | 0.9231 (24) | 0.8846 (23) | 0.9231 (24) |
| knowledge-update | 15 | 1.0 (15) | 0.4 (6) | 1.0 (15) |
| **Overall** | 94 | 0.9787 (92) | 0.8617 (81) | 0.9787 (92) |

## Notes per question

When the question is asked. Total, active and faded are averages.

| Kind | Questions | Total | Active | Faded | Most faded | Questions with any faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 657.5 | 0.0 | 0 | 0 |
| single-session-preference | 6 | 665.3 | 661.7 | 0.0 | 0 | 0 |
| single-session-assistant | 11 | 653.4 | 650.5 | 0.0 | 0 | 0 |
| multi-session | 26 | 638.2 | 635.3 | 0.0 | 0 | 0 |
| temporal-reasoning | 27 | 639.7 | 545.7 | 91.0 | 698 | 8 |
| knowledge-update | 16 | 674.5 | 495.0 | 176.6 | 465 | 10 |
| **Overall** | 100 | 650.9 | 595.0 | 52.8 | 698 | 18 |

## Forgotten evidence

For the answerable questions: the share, and in brackets the number, where an evidence message
that produced at least one note has no active note left when the question is asked. And how
many of the evidence messages with notes that is. On knowledge-update questions, the messages of
every evidence chat but the latest hold an old value, which is meant to be forgotten, so they are
counted on their own (spec section 12.3).

A wrongly forgotten message is replaced by an update when one of its notes was superseded by a
note that is still active, and otherwise has no note left. A question can count in both.

| Kind | Questions | Wrongly forgotten | No note left | Replaced by an update | Evidence messages |
| --- | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 13 | 0.000 (0) | 0.000 (0) | 0.000 (0) | 0 of 14 |
| single-session-preference | 6 | 0.000 (0) | 0.000 (0) | 0.000 (0) | 0 of 8 |
| single-session-assistant | 11 | 0.000 (0) | 0.000 (0) | 0.000 (0) | 0 of 11 |
| multi-session | 23 | 0.000 (0) | 0.000 (0) | 0.000 (0) | 0 of 55 |
| temporal-reasoning | 26 | 0.115 (3) | 0.115 (3) | 0.000 (0) | 7 of 50 |
| knowledge-update | 15 | 0.000 (0) | 0.000 (0) | 0.000 (0) | 0 of 15 |
| **Overall** | 94 | 0.032 (3) | 0.032 (3) | 0.000 (0) | 7 of 153 |

The messages replaced by an update:

None.

| Kind | Questions | Old value forgotten | Evidence messages |
| --- | ---: | ---: | ---: |
| knowledge-update | 15 | 0.600 (9) | 9 of 14 |

## Stale evidence

For the answerable knowledge-update questions: how many have an evidence message in an evidence
chat before the latest one, which holds the old value, and the share, and in brackets the number,
where a note from such a message is among the notes returned. And the share where consolidation
hid such a note with a note from an evidence message of the latest evidence chat: the old value
replaced, counted by note (spec section 12.3).

| Kind | Questions | With an old value | Stale evidence returned | Old value replaced |
| --- | ---: | ---: | ---: | ---: |
| knowledge-update | 15 | 14 | 0.333 (5) | 0.067 (1) |

- Old value replaced: `06db6396`

## Consolidation

The pairs the model listed, over all the questions (spec section 8.3). A pair is dropped when its
quotes do not name the notes its numbers name: 13 of 319 (0.041). A label is skipped when an earlier label hid one of its notes, or
when the new note was already merged into a more similar one.

| Relation | Received | Dropped | Applied | Skipped | Why skipped |
| --- | ---: | ---: | ---: | ---: | ---: |
| SAME | 98 | 7 | 91 | 0 |  |
| UPDATES | 219 | 6 | 211 | 2 | older note not active: 2 |
| REMOVES | 2 | 0 | 2 | 0 |  |

Notes per question when the question is asked, on average, by what hid them:

| Kind | Questions | Total | Active | Merged | Superseded | Removed | Faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 657.5 | 1.6 | 1.9 | 0.0 | 0.0 |
| single-session-preference | 6 | 665.3 | 661.7 | 1.0 | 2.7 | 0.0 | 0.0 |
| single-session-assistant | 11 | 653.4 | 650.5 | 0.5 | 2.4 | 0.0 | 0.0 |
| multi-session | 26 | 638.2 | 635.3 | 0.8 | 2.1 | 0.0 | 0.0 |
| temporal-reasoning | 27 | 639.7 | 545.7 | 1.0 | 2.0 | 0.0 | 91.0 |
| knowledge-update | 16 | 674.5 | 495.0 | 0.6 | 2.2 | 0.1 | 176.6 |
| **Overall** | 100 | 650.9 | 595.0 | 0.9 | 2.1 | 0.0 | 52.8 |

The similarity of the two notes of each label that was applied:

| Relation | Applied | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME | 91 | 0.694 | 0.882 | 0.987 |
| UPDATES | 211 | 0.682 | 0.810 | 0.912 |
| REMOVES | 2 | 0.723 | 0.765 | 0.807 |

## Reinforcement

|  | Touches | Per question | Strength added | Per question | Share of strength |
| --- | ---: | ---: | ---: | ---: | ---: |
| By search | 40,106 | 401.1 | 3,953.3 | 39.5 | 0.981 |
| By repeat | 157 | 1.6 | 76.8 | 0.8 | 0.019 |

How similar the search touches were to the message that made them:

| Similarity | Touches | Share |
| --- | ---: | ---: |
| 0.3 to 0.4 | 32,029 | 0.799 |
| 0.4 to 0.5 | 6,671 | 0.166 |
| 0.5 to 0.6 | 1,214 | 0.030 |
| 0.6 to 0.7 | 174 | 0.004 |
| 0.7 to 0.8 | 16 | 0.000 |
| 0.8 to 0.9 | 2 | 0.000 |

## Reader tokens, read 1

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 144,386 | 1,443.9 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 4,963 | 49.6 |
| of which reasoning | 1,546 | 15.5 |
