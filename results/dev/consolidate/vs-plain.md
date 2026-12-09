# consolidate against plain

- Questions: 100
- Questions that got other notes than plain: 32
- Questions that got the same notes in another order: 17
- Questions that got exactly the same notes: 51

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is this
version's score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | consolidate | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.778 | **-0.056** | -0.222 to +0.111 | 1 | 2 | 3 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.615 | **+0.000** | -0.077 to +0.077 | 3 | 4 | 19 |
| temporal-reasoning | 27 | 0.741 | 0.753 | **+0.012** | -0.074 to +0.086 | 3 | 2 | 22 |
| knowledge-update | 16 | 0.896 | 0.917 | **+0.021** | -0.062 to +0.125 | 1 | 1 | 14 |
| **Overall** | 100 | 0.773 | 0.777 | **+0.003** | -0.030 to +0.040 | 8 | 9 | 83 |

## Difference by what was forgotten

A question can be in more than one of the first three rows.

| What was forgotten | Questions | plain | consolidate | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 0 | - | - | - | - | 0 | 0 | 0 |
| Evidence wrongly forgotten, replaced by an update | 1 | 0.000 | 0.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 1 |
| Old value forgotten | 0 | - | - | - | - | 0 | 0 | 0 |
| Notes forgotten, but no evidence | 90 | 0.778 | 0.785 | **+0.007** | -0.030 to +0.048 | 8 | 8 | 74 |
| Every note still active | 9 | 0.815 | 0.778 | **-0.037** | -0.111 to +0.000 | 0 | 1 | 8 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| plain | 15 | 0.933 (14) |
| consolidate | 15 | 0.933 (14) |

- No longer returned with consolidate: none
- Returned only with consolidate: none
- Old value replaced with consolidate, counted by note: `f9e8c073`

## Every question whose score changed

| Question | Kind | plain | consolidate | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| a3045048 | temporal-reasoning | 3 of 3 | 1 of 3 | other notes |
| 1a1907b4 | single-session-preference | 3 of 3 | 2 of 3 | the same |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 0 of 3 | another order |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | the same |
| 85fa3a3f | multi-session | 3 of 3 | 2 of 3 | the same |
| 92a0aa75 | multi-session | 3 of 3 | 2 of 3 | the same |
| 9ee3ecd6 | multi-session | 1 of 3 | 0 of 3 | another order |
| a2f3aa27 | knowledge-update | 1 of 3 | 0 of 3 | another order |
| a89d7624 | single-session-preference | 3 of 3 | 2 of 3 | other notes |
| 0edc2aef | single-session-preference | 2 of 3 | 3 of 3 | the same |
| 3a704032 | multi-session | 1 of 3 | 2 of 3 | another order |
| gpt4_194be4b3 | multi-session | 2 of 3 | 3 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 3 of 3 | another order |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 1 of 3 | the same |
| 031748ae_abs | knowledge-update | 0 of 3 | 2 of 3 | the same |
| e25c3b8d | multi-session | 0 of 3 | 2 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 3 of 3 | another order |
