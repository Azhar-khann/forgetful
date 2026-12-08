# Summary of reinforce

- Questions: 100, each read three times from the same notes
- Judge: gpt-6-luna

## Accuracy

A question's score is the share of its three reads judged right. Accuracy is the average of
these scores. The unanswerable questions also count in their own kind.

| Kind | Questions | Accuracy | Read 1 | Read 2 | Read 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | **1.000** | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | **0.722** | 0.833 | 0.667 | 0.667 |
| single-session-assistant | 11 | **0.758** | 0.818 | 0.727 | 0.727 |
| multi-session | 26 | **0.564** | 0.538 | 0.615 | 0.538 |
| temporal-reasoning | 27 | **0.778** | 0.741 | 0.815 | 0.778 |
| knowledge-update | 16 | **0.875** | 0.875 | 0.875 | 0.875 |
| **Overall** | 100 | **0.763** | 0.760 | 0.780 | 0.750 |
| **Unanswerable questions** | 6 | **0.722** | 0.667 | 0.833 | 0.667 |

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
| temporal-reasoning | 26 | 0.9615 (25) | 0.9615 (25) | 1.0 (26) |
| knowledge-update | 15 | 1.0 (15) | 1.0 (15) | 1.0 (15) |
| **Overall** | 94 | 0.9894 (93) | 0.9787 (92) | 1.0 (94) |

## Notes per question

When the question is asked. Total, active and faded are averages.

| Kind | Questions | Total | Active | Faded | Most faded | Questions with any faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 661.0 | 0.0 | 0 | 0 |
| single-session-preference | 6 | 665.3 | 665.3 | 0.0 | 0 | 0 |
| single-session-assistant | 11 | 653.4 | 653.4 | 0.0 | 0 | 0 |
| multi-session | 26 | 638.2 | 638.2 | 0.0 | 0 | 0 |
| temporal-reasoning | 27 | 639.7 | 639.7 | 0.0 | 0 | 0 |
| knowledge-update | 16 | 674.5 | 674.5 | 0.0 | 0 | 0 |
| **Overall** | 100 | 650.9 | 650.9 | 0.0 | 0 | 0 |

## Wrongly forgotten

For the answerable questions: the share, and in brackets the number, where an evidence message
that produced at least one note has no active note left when the question is asked. And how
many of the evidence messages with notes that is.

| Kind | Questions | Wrongly forgotten | Evidence messages |
| --- | ---: | ---: | ---: |
| single-session-user | 13 | 0.000 (0) | 0 of 14 |
| single-session-preference | 6 | 0.000 (0) | 0 of 8 |
| single-session-assistant | 11 | 0.000 (0) | 0 of 11 |
| multi-session | 23 | 0.000 (0) | 0 of 55 |
| temporal-reasoning | 26 | 0.000 (0) | 0 of 50 |
| knowledge-update | 15 | 0.000 (0) | 0 of 29 |
| **Overall** | 94 | 0.000 (0) | 0 of 167 |

## Reinforcement

|  | Touches | Per question | Strength added | Per question | Share of strength |
| --- | ---: | ---: | ---: | ---: | ---: |
| By search | 119,719 | 1,197.2 | 6,815.7 | 68.2 | 0.990 |
| By repeat | 166 | 1.7 | 71.3 | 0.7 | 0.010 |

How similar the search touches were to the message that made them:

| Similarity | Touches | Share |
| --- | ---: | ---: |
| -0.1 to 0.0 | 17 | 0.000 |
| 0.0 to 0.1 | 1,781 | 0.015 |
| 0.1 to 0.2 | 29,304 | 0.245 |
| 0.2 to 0.3 | 56,843 | 0.475 |
| 0.3 to 0.4 | 24,083 | 0.201 |
| 0.4 to 0.5 | 6,250 | 0.052 |
| 0.5 to 0.6 | 1,243 | 0.010 |
| 0.6 to 0.7 | 179 | 0.001 |
| 0.7 to 0.8 | 17 | 0.000 |
| 0.8 to 0.9 | 2 | 0.000 |

## Reader tokens, read 1

|  | Total | Per question |
| --- | ---: | ---: |
| Input | 146,400 | 1,464.0 |
| of which cached | 0 | 0.0 |
| of which cache writes | 0 | 0.0 |
| Output | 4,202 | 42.0 |
| of which reasoning | 743 | 7.4 |
