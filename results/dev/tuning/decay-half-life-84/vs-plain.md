# decay-half-life-84 against plain

- Questions: 100
- Questions that got other notes than plain: 56
- Questions that got the same notes in another order: 38
- Questions that got exactly the same notes: 6

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is decay-half-life-84's
score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | decay-half-life-84 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.611 | **-0.222** | -0.444 to -0.056 | 0 | 3 | 3 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.590 | **-0.026** | -0.141 to +0.090 | 4 | 4 | 18 |
| temporal-reasoning | 27 | 0.741 | 0.778 | **+0.037** | -0.012 to +0.086 | 4 | 1 | 22 |
| knowledge-update | 16 | 0.896 | 0.854 | **-0.042** | -0.146 to +0.042 | 1 | 2 | 13 |
| **Overall** | 100 | 0.773 | 0.757 | **-0.017** | -0.057 to +0.023 | 9 | 10 | 81 |

## Difference by what was forgotten

What decay-half-life-84 forgot. A question can be in more than one of the first three rows.

| What was forgotten | Questions | plain | decay-half-life-84 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 1 | 0.000 | 0.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 1 |
| Evidence wrongly forgotten, replaced by an update | 0 | - | - | - | - | 0 | 0 | 0 |
| Old value forgotten | 0 | - | - | - | - | 0 | 0 | 0 |
| Notes forgotten, but no evidence | 1 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 1 |
| Every note still active | 98 | 0.779 | 0.762 | **-0.017** | -0.058 to +0.024 | 9 | 10 | 79 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| plain | 15 | 0.933 (14) |
| decay-half-life-84 | 15 | 0.933 (14) |

- No longer returned with decay-half-life-84: none
- Returned only with decay-half-life-84: none
- Old value replaced with decay-half-life-84, counted by note: none

## Every question whose score changed

| Question | Kind | plain | decay-half-life-84 | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 00ca467f | multi-session | 3 of 3 | 0 of 3 | another order |
| 0977f2af | knowledge-update | 3 of 3 | 1 of 3 | other notes |
| 0edc2aef | single-session-preference | 2 of 3 | 0 of 3 | another order |
| 85fa3a3f | multi-session | 3 of 3 | 1 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 0 of 3 | the same |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | another order |
| 92a0aa75 | multi-session | 3 of 3 | 2 of 3 | other notes |
| a2f3aa27 | knowledge-update | 1 of 3 | 0 of 3 | other notes |
| a89d7624 | single-session-preference | 3 of 3 | 2 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| 031748ae_abs | knowledge-update | 0 of 3 | 1 of 3 | other notes |
| 73d42213 | multi-session | 0 of 3 | 1 of 3 | other notes |
| 7405e8b1 | multi-session | 0 of 3 | 1 of 3 | another order |
| 9ee3ecd6 | multi-session | 1 of 3 | 2 of 3 | another order |
| b46e15ed | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| eac54add | temporal-reasoning | 0 of 3 | 1 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 2 of 3 | another order |
| 3a704032 | multi-session | 1 of 3 | 3 of 3 | other notes |
