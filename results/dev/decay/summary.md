# Summary of decay

- Questions: 100, each read three times from the same notes
- Judge: gpt-6-luna

## Accuracy

A question's score is the share of its three reads judged right. Accuracy is the average of
these scores. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy | Read 1 | Read 2 | Read 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | **1.000** | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | **0.500** | 0.500 | 0.333 | 0.667 |
| single-session-assistant | 11 | **0.727** | 0.727 | 0.727 | 0.727 |
| multi-session | 26 | **0.526** | 0.538 | 0.538 | 0.500 |
| temporal-reasoning | 27 | **0.704** | 0.704 | 0.704 | 0.704 |
| knowledge-update | 16 | **0.708** | 0.688 | 0.688 | 0.750 |
| **Overall** | 100 | **0.690** | 0.690 | 0.680 | 0.700 |
| **Unanswerable questions** | 6 | **0.722** | 0.667 | 0.667 | 0.833 |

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
| single-session-user | 14 | 661.0 | 661.0 | 0.0 | 0 | 0 |
| single-session-preference | 6 | 665.3 | 665.3 | 0.0 | 0 | 0 |
| single-session-assistant | 11 | 653.4 | 653.4 | 0.0 | 0 | 0 |
| multi-session | 26 | 638.2 | 638.2 | 0.0 | 0 | 0 |
| temporal-reasoning | 27 | 639.7 | 545.5 | 94.3 | 698 | 8 |
| knowledge-update | 16 | 674.5 | 490.1 | 184.4 | 466 | 10 |
| **Overall** | 100 | 650.9 | 596.0 | 55.0 | 698 | 18 |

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
| knowledge-update | 15 | 14 | 0.333 (5) | 0.000 (0) |

- Old value replaced: none

## Reader tokens, read 1

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 142,485 | 1,424.8 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 4,142 | 41.4 |
| of which reasoning | 795 | 8.0 |
