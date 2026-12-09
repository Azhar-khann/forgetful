# Summary of consolidate

- Questions: 100, each read three times from the same notes
- Judge: gpt-6-luna

## Accuracy

A question's score is the share of its three reads judged right. Accuracy is the average of
these scores. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy | Read 1 | Read 2 | Read 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | **1.000** | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | **0.778** | 0.833 | 0.500 | 1.000 |
| single-session-assistant | 11 | **0.727** | 0.727 | 0.727 | 0.727 |
| multi-session | 26 | **0.615** | 0.577 | 0.654 | 0.615 |
| temporal-reasoning | 27 | **0.753** | 0.815 | 0.741 | 0.704 |
| knowledge-update | 16 | **0.917** | 0.938 | 0.938 | 0.875 |
| **Overall** | 100 | **0.777** | 0.790 | 0.770 | 0.770 |
| **Unanswerable questions** | 6 | **0.833** | 0.833 | 1.000 | 0.667 |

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
| single-session-user | 14 | 661.0 | 657.6 | 0.0 | 0 | 0 |
| single-session-preference | 6 | 665.3 | 663.0 | 0.0 | 0 | 0 |
| single-session-assistant | 11 | 653.4 | 651.5 | 0.0 | 0 | 0 |
| multi-session | 26 | 638.2 | 635.2 | 0.0 | 0 | 0 |
| temporal-reasoning | 27 | 639.7 | 636.7 | 0.0 | 0 | 0 |
| knowledge-update | 16 | 674.5 | 672.1 | 0.0 | 0 | 0 |
| **Overall** | 100 | 650.9 | 648.1 | 0.0 | 0 | 0 |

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
| multi-session | 23 | 0.043 (1) | 0.000 (0) | 0.043 (1) | 1 of 55 |
| temporal-reasoning | 26 | 0.000 (0) | 0.000 (0) | 0.000 (0) | 0 of 50 |
| knowledge-update | 15 | 0.000 (0) | 0.000 (0) | 0.000 (0) | 0 of 15 |
| **Overall** | 94 | 0.011 (1) | 0.000 (0) | 0.011 (1) | 1 of 153 |

The messages replaced by an update:

- `37f165cf`, s10:1: note 533827 superseded by note 533828, made from s10:7

| Kind | Questions | Old value forgotten | Evidence messages |
| --- | ---: | ---: | ---: |
| knowledge-update | 15 | 0.000 (0) | 0 of 14 |

## Stale evidence

For the answerable knowledge-update questions: how many have an evidence message in an evidence
chat before the latest one, which holds the old value, and the share, and in brackets the number,
where a note from such a message is among the notes returned. And the share where consolidation
hid such a note with a note from an evidence message of the latest evidence chat: the old value
replaced, counted by note (spec section 12.3).

| Kind | Questions | With an old value | Stale evidence returned | Old value replaced |
| --- | ---: | ---: | ---: | ---: |
| knowledge-update | 15 | 14 | 0.933 (14) | 0.067 (1) |

- Old value replaced: `f9e8c073`

## Consolidation

The pairs the model listed, over all the questions (spec section 8.3). A pair is dropped when its
quotes do not name the notes its numbers name. A label is skipped when an earlier label hid one of
its notes, or when the new note was already merged into a more similar one.

Pairs dropped: 16 of 300 (0.053).

| Relation | Received | Dropped | Applied | Skipped | Why skipped |
| --- | ---: | ---: | ---: | ---: | ---: |
| SAME | 108 | 11 | 97 | 0 |  |
| UPDATES | 190 | 5 | 181 | 4 | older note not active: 4 |
| REMOVES | 2 | 0 | 2 | 0 |  |

Notes per question when the question is asked, on average, by what hid them:

| Kind | Questions | Total | Active | Merged | Superseded | Removed | Faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 657.6 | 1.5 | 1.9 | 0.0 | 0.0 |
| single-session-preference | 6 | 665.3 | 663.0 | 1.0 | 1.3 | 0.0 | 0.0 |
| single-session-assistant | 11 | 653.4 | 651.5 | 0.3 | 1.5 | 0.1 | 0.0 |
| multi-session | 26 | 638.2 | 635.2 | 0.9 | 2.1 | 0.0 | 0.0 |
| temporal-reasoning | 27 | 639.7 | 636.7 | 1.2 | 1.8 | 0.0 | 0.0 |
| knowledge-update | 16 | 674.5 | 672.1 | 0.7 | 1.8 | 0.0 | 0.0 |
| **Overall** | 100 | 650.9 | 648.1 | 1.0 | 1.8 | 0.0 | 0.0 |

The similarity of the two notes of each label that was applied:

| Relation | Applied | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME | 97 | 0.665 | 0.870 | 0.981 |
| UPDATES | 181 | 0.704 | 0.814 | 0.923 |
| REMOVES | 2 | 0.717 | 0.736 | 0.755 |

## Reader tokens, read 1

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 145,019 | 1,450.2 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 5,201 | 52.0 |
| of which reasoning | 1,697 | 17.0 |
