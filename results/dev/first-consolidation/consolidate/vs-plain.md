# consolidate against plain

- Questions: 100
- Questions that got other notes than plain: 40
- Questions that got the same notes in another order: 14
- Questions that got exactly the same notes: 46

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is this
version's score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | consolidate | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.944 | **+0.111** | +0.000 to +0.333 | 1 | 0 | 5 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.641 | **+0.026** | -0.064 to +0.115 | 5 | 3 | 18 |
| temporal-reasoning | 27 | 0.741 | 0.802 | **+0.062** | -0.012 to +0.148 | 4 | 1 | 22 |
| knowledge-update | 16 | 0.896 | 0.917 | **+0.021** | -0.062 to +0.125 | 1 | 1 | 14 |
| **Overall** | 100 | 0.773 | 0.807 | **+0.033** | -0.003 to +0.073 | 11 | 5 | 84 |

## Difference by what was forgotten

A question can be in both of the first two rows.

| What was forgotten | Questions | plain | consolidate | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten | 1 | 0.000 | 0.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 1 |
| Old value forgotten | 0 | - | - | - | - | 0 | 0 | 0 |
| Notes forgotten, but no evidence | 92 | 0.790 | 0.833 | **+0.043** | +0.011 to +0.083 | 10 | 3 | 79 |
| Every note still active | 7 | 0.667 | 0.571 | **-0.095** | -0.333 to +0.095 | 1 | 2 | 4 |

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

## Every question whose score changed

| Question | Kind | plain | consolidate | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 92a0aa75 | multi-session | 3 of 3 | 1 of 3 | the same |
| 00ca467f | multi-session | 3 of 3 | 2 of 3 | other notes |
| 85fa3a3f | multi-session | 3 of 3 | 2 of 3 | the same |
| a2f3aa27 | knowledge-update | 1 of 3 | 0 of 3 | another order |
| bcbe585f | temporal-reasoning | 3 of 3 | 2 of 3 | other notes |
| 09ba9854_abs | multi-session | 1 of 3 | 2 of 3 | the same |
| 51c32626 | multi-session | 1 of 3 | 2 of 3 | the same |
| b46e15ed | temporal-reasoning | 2 of 3 | 3 of 3 | the same |
| e25c3b8d | multi-session | 0 of 3 | 1 of 3 | other notes |
| gpt4_194be4b3 | multi-session | 2 of 3 | 3 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 3 of 3 | another order |
| 031748ae_abs | knowledge-update | 0 of 3 | 2 of 3 | other notes |
| 3a704032 | multi-session | 1 of 3 | 3 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 3 of 3 | another order |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 2 of 3 | the same |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 3 of 3 | the same |
