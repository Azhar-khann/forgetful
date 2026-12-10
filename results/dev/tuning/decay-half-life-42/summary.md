# Summary of decay-half-life-42

- Questions: 100, each read three times from the same notes
- Judge: gpt-6-luna

## Accuracy

A question's score is the share of its three reads judged right. Accuracy is the average of
these scores. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy | Read 1 | Read 2 | Read 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | **1.000** | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | **0.556** | 0.500 | 0.333 | 0.833 |
| single-session-assistant | 11 | **0.758** | 0.727 | 0.818 | 0.727 |
| multi-session | 26 | **0.590** | 0.615 | 0.615 | 0.538 |
| temporal-reasoning | 27 | **0.790** | 0.815 | 0.778 | 0.778 |
| knowledge-update | 16 | **0.854** | 0.875 | 0.875 | 0.812 |
| **Overall** | 100 | **0.760** | 0.770 | 0.760 | 0.750 |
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
| multi-session | 23 | 1.0 (23) | 0.9565 (22) | 1.0 (23) |
| temporal-reasoning | 26 | 0.9231 (24) | 0.9231 (24) | 0.9231 (24) |
| knowledge-update | 15 | 1.0 (15) | 0.6667 (10) | 1.0 (15) |
| **Overall** | 94 | 0.9787 (92) | 0.9149 (86) | 0.9787 (92) |

## Notes per question

When the question is asked. Total, active and faded are averages.

| Kind | Questions | Total | Active | Faded | Most faded | Questions with any faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 661.0 | 0.0 | 0 | 0 |
| single-session-preference | 6 | 665.3 | 665.3 | 0.0 | 0 | 0 |
| single-session-assistant | 11 | 653.4 | 653.4 | 0.0 | 0 | 0 |
| multi-session | 26 | 638.2 | 638.2 | 0.0 | 0 | 0 |
| temporal-reasoning | 27 | 639.7 | 592.8 | 46.9 | 698 | 2 |
| knowledge-update | 16 | 674.5 | 603.8 | 70.7 | 400 | 9 |
| **Overall** | 100 | 650.9 | 626.9 | 24.0 | 698 | 11 |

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
| temporal-reasoning | 26 | 0.077 (2) | 0.077 (2) | 0.000 (0) | 4 of 50 |
| knowledge-update | 15 | 0.000 (0) | 0.000 (0) | 0.000 (0) | 0 of 15 |
| **Overall** | 94 | 0.021 (2) | 0.021 (2) | 0.000 (0) | 4 of 153 |

The messages replaced by an update:

None.

| Kind | Questions | Old value forgotten | Evidence messages |
| --- | ---: | ---: | ---: |
| knowledge-update | 15 | 0.333 (5) | 5 of 14 |

## Stale evidence

For the answerable knowledge-update questions: how many have an evidence message in an evidence
chat before the latest one, which holds the old value, and the share, and in brackets the number,
where a note from such a message is among the notes returned. And the share where consolidation
hid such a note with a note from an evidence message of the latest evidence chat: the old value
replaced, counted by note (spec section 12.3).

| Kind | Questions | With an old value | Stale evidence returned | Old value replaced |
| --- | ---: | ---: | ---: | ---: |
| knowledge-update | 15 | 14 | 0.600 (9) | 0.000 (0) |

- Old value replaced: none

## Reader tokens, read 1

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 142,740 | 1,427.4 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 4,818 | 48.2 |
| of which reasoning | 1,445 | 14.4 |
