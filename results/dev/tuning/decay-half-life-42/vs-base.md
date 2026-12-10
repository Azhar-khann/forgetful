# decay-half-life-42 against decay

- Questions: 100
- Questions that got other notes than decay: 70
- Questions that got the same notes in another order: 26
- Questions that got exactly the same notes: 4

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is decay-half-life-42's
score minus decay's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | decay | decay-half-life-42 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.500 | 0.556 | **+0.056** | -0.167 to +0.333 | 1 | 1 | 4 |
| single-session-assistant | 11 | 0.727 | 0.758 | **+0.030** | +0.000 to +0.091 | 1 | 0 | 10 |
| multi-session | 26 | 0.526 | 0.590 | **+0.064** | -0.026 to +0.179 | 3 | 2 | 21 |
| temporal-reasoning | 27 | 0.704 | 0.790 | **+0.086** | -0.037 to +0.222 | 5 | 2 | 20 |
| knowledge-update | 16 | 0.708 | 0.854 | **+0.146** | +0.021 to +0.292 | 4 | 0 | 12 |
| **Overall** | 100 | 0.690 | 0.760 | **+0.070** | +0.020 to +0.123 | 14 | 5 | 81 |

## Difference by what was forgotten

What decay-half-life-42 forgot. A question can be in more than one of the first three rows.

| What was forgotten | Questions | decay | decay-half-life-42 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 2 | 0.000 | 0.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 2 |
| Evidence wrongly forgotten, replaced by an update | 0 | - | - | - | - | 0 | 0 | 0 |
| Old value forgotten | 5 | 0.800 | 0.800 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 5 |
| Notes forgotten, but no evidence | 4 | 0.750 | 1.000 | **+0.250** | +0.000 to +0.750 | 1 | 0 | 3 |
| Every note still active | 89 | 0.697 | 0.764 | **+0.067** | +0.015 to +0.127 | 13 | 5 | 71 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| decay | 15 | 0.333 (5) |
| decay-half-life-42 | 15 | 0.600 (9) |

- No longer returned with decay-half-life-42: none
- Returned only with decay-half-life-42: `06db6396`, `08e075c7`, `b01defab`, `c4ea545c`
- Old value replaced with decay-half-life-42, counted by note: none

## Every question whose score changed

| Question | Kind | decay | decay-half-life-42 | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| gpt4_65aabe59 | temporal-reasoning | 2 of 3 | 0 of 3 | other notes |
| 92a0aa75 | multi-session | 1 of 3 | 0 of 3 | other notes |
| a3045048 | temporal-reasoning | 3 of 3 | 2 of 3 | another order |
| a89d7624 | single-session-preference | 2 of 3 | 1 of 3 | other notes |
| e25c3b8d | multi-session | 1 of 3 | 0 of 3 | other notes |
| 031748ae_abs | knowledge-update | 1 of 3 | 2 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 2 of 3 | another order |
| 778164c6 | single-session-assistant | 0 of 3 | 1 of 3 | other notes |
| a2f3aa27 | knowledge-update | 0 of 3 | 1 of 3 | another order |
| eac54add | temporal-reasoning | 0 of 3 | 1 of 3 | another order |
| 0977f2af | knowledge-update | 0 of 3 | 2 of 3 | other notes |
| 09ba9854_abs | multi-session | 0 of 3 | 2 of 3 | another order |
| caf03d32 | single-session-preference | 0 of 3 | 2 of 3 | other notes |
| gpt4_194be4b3 | multi-session | 1 of 3 | 3 of 3 | other notes |
| gpt4_e414231f | temporal-reasoning | 0 of 3 | 2 of 3 | other notes |
| 00ca467f | multi-session | 0 of 3 | 3 of 3 | other notes |
| b46e15ed | temporal-reasoning | 0 of 3 | 3 of 3 | other notes |
| c4ea545c | knowledge-update | 0 of 3 | 3 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 0 of 3 | 3 of 3 | another order |
