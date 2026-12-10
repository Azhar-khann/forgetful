# decay-half-life-42 against plain

- Questions: 100
- Questions that got other notes than plain: 75
- Questions that got the same notes in another order: 23
- Questions that got exactly the same notes: 2

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is decay-half-life-42's
score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | decay-half-life-42 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.556 | **-0.278** | -0.444 to -0.111 | 0 | 4 | 2 |
| single-session-assistant | 11 | 0.727 | 0.758 | **+0.030** | +0.000 to +0.091 | 1 | 0 | 10 |
| multi-session | 26 | 0.615 | 0.590 | **-0.026** | -0.141 to +0.077 | 3 | 4 | 19 |
| temporal-reasoning | 27 | 0.741 | 0.790 | **+0.049** | -0.062 to +0.160 | 6 | 2 | 19 |
| knowledge-update | 16 | 0.896 | 0.854 | **-0.042** | -0.208 to +0.104 | 1 | 2 | 13 |
| **Overall** | 100 | 0.773 | 0.760 | **-0.013** | -0.067 to +0.037 | 11 | 12 | 77 |

## Difference by what was forgotten

What decay-half-life-42 forgot. A question can be in more than one of the first three rows.

| What was forgotten | Questions | plain | decay-half-life-42 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 2 | 0.500 | 0.000 | **-0.500** | -1.000 to +0.000 | 0 | 1 | 1 |
| Evidence wrongly forgotten, replaced by an update | 0 | - | - | - | - | 0 | 0 | 0 |
| Old value forgotten | 5 | 1.000 | 0.800 | **-0.200** | -0.600 to +0.000 | 0 | 1 | 4 |
| Notes forgotten, but no evidence | 4 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 4 |
| Every note still active | 89 | 0.757 | 0.764 | **+0.007** | -0.041 to +0.056 | 11 | 10 | 68 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| plain | 15 | 0.933 (14) |
| decay-half-life-42 | 15 | 0.600 (9) |

- No longer returned with decay-half-life-42: `031748ae`, `59524333`, `603deb26`, `e61a7584`, `f9e8c073`
- Returned only with decay-half-life-42: none
- Old value replaced with decay-half-life-42, counted by note: none

## Every question whose score changed

| Question | Kind | plain | decay-half-life-42 | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 031748ae | knowledge-update | 3 of 3 | 0 of 3 | other notes |
| 92a0aa75 | multi-session | 3 of 3 | 0 of 3 | other notes |
| gpt4_4ef30696 | temporal-reasoning | 3 of 3 | 0 of 3 | other notes |
| a89d7624 | single-session-preference | 3 of 3 | 1 of 3 | other notes |
| 0977f2af | knowledge-update | 3 of 3 | 2 of 3 | other notes |
| 0edc2aef | single-session-preference | 2 of 3 | 1 of 3 | another order |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | other notes |
| 85fa3a3f | multi-session | 3 of 3 | 2 of 3 | other notes |
| 9ee3ecd6 | multi-session | 1 of 3 | 0 of 3 | other notes |
| a3045048 | temporal-reasoning | 3 of 3 | 2 of 3 | another order |
| caf03d32 | single-session-preference | 3 of 3 | 2 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| 09ba9854_abs | multi-session | 1 of 3 | 2 of 3 | another order |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 2 of 3 | the same |
| 778164c6 | single-session-assistant | 0 of 3 | 1 of 3 | other notes |
| b46e15ed | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| eac54add | temporal-reasoning | 0 of 3 | 1 of 3 | other notes |
| gpt4_194be4b3 | multi-session | 2 of 3 | 3 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| 031748ae_abs | knowledge-update | 0 of 3 | 2 of 3 | other notes |
| 3a704032 | multi-session | 1 of 3 | 3 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 3 of 3 | another order |
| gpt4_e414231f | temporal-reasoning | 0 of 3 | 2 of 3 | other notes |
