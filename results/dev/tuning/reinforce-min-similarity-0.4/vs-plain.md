# reinforce-min-similarity-0.4 against plain

- Questions: 100
- Questions that got other notes than plain: 77
- Questions that got the same notes in another order: 22
- Questions that got exactly the same notes: 1

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is reinforce-min-similarity-0.4's
score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | reinforce-min-similarity-0.4 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.667 | **-0.167** | -0.389 to +0.000 | 0 | 2 | 4 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.577 | **-0.038** | -0.103 to +0.026 | 1 | 3 | 22 |
| temporal-reasoning | 27 | 0.741 | 0.790 | **+0.049** | -0.012 to +0.123 | 4 | 1 | 22 |
| knowledge-update | 16 | 0.896 | 0.896 | **+0.000** | -0.083 to +0.104 | 1 | 2 | 13 |
| **Overall** | 100 | 0.773 | 0.767 | **-0.007** | -0.040 to +0.027 | 6 | 8 | 86 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| plain | 15 | 0.933 (14) |
| reinforce-min-similarity-0.4 | 15 | 0.933 (14) |

- No longer returned with reinforce-min-similarity-0.4: none
- Returned only with reinforce-min-similarity-0.4: none
- Old value replaced with reinforce-min-similarity-0.4, counted by note: none

## Every question whose score changed

| Question | Kind | plain | reinforce-min-similarity-0.4 | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 0edc2aef | single-session-preference | 2 of 3 | 0 of 3 | other notes |
| 92a0aa75 | multi-session | 3 of 3 | 1 of 3 | other notes |
| 0977f2af | knowledge-update | 3 of 3 | 2 of 3 | other notes |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | another order |
| 9ee3ecd6 | multi-session | 1 of 3 | 0 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| f9e8c073 | knowledge-update | 3 of 3 | 2 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 1 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 2 of 3 | another order |
| 7405e8b1 | multi-session | 0 of 3 | 1 of 3 | other notes |
| b46e15ed | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 1 of 3 | another order |
| 031748ae_abs | knowledge-update | 0 of 3 | 2 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 3 of 3 | other notes |
