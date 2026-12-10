# reinforce against plain

- Questions: 100
- Questions that got other notes than plain: 98
- Questions that got the same notes in another order: 2
- Questions that got exactly the same notes: 0

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is reinforce's
score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | reinforce | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.778 | **-0.056** | -0.167 to +0.000 | 0 | 1 | 5 |
| single-session-assistant | 11 | 0.727 | 0.697 | **-0.030** | -0.091 to +0.000 | 0 | 1 | 10 |
| multi-session | 26 | 0.615 | 0.564 | **-0.051** | -0.128 to +0.026 | 2 | 5 | 19 |
| temporal-reasoning | 27 | 0.741 | 0.778 | **+0.037** | -0.025 to +0.111 | 4 | 2 | 21 |
| knowledge-update | 16 | 0.896 | 0.917 | **+0.021** | +0.000 to +0.062 | 1 | 0 | 15 |
| **Overall** | 100 | 0.773 | 0.767 | **-0.007** | -0.037 to +0.023 | 7 | 9 | 84 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| plain | 15 | 0.933 (14) |
| reinforce | 15 | 0.933 (14) |

- No longer returned with reinforce: none
- Returned only with reinforce: none
- Old value replaced with reinforce, counted by note: none

## Every question whose score changed

| Question | Kind | plain | reinforce | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| gpt4_194be4b3 | multi-session | 2 of 3 | 0 of 3 | other notes |
| 09ba9854_abs | multi-session | 1 of 3 | 0 of 3 | other notes |
| 8464fc84 | single-session-assistant | 3 of 3 | 2 of 3 | other notes |
| 85fa3a3f | multi-session | 3 of 3 | 2 of 3 | another order |
| 92a0aa75 | multi-session | 3 of 3 | 2 of 3 | other notes |
| 9ee3ecd6 | multi-session | 1 of 3 | 0 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 1 of 3 | other notes |
| gpt4_7de946e7 | temporal-reasoning | 3 of 3 | 2 of 3 | other notes |
| 031748ae_abs | knowledge-update | 0 of 3 | 1 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 2 of 3 | other notes |
| 3a704032 | multi-session | 1 of 3 | 2 of 3 | other notes |
| 7405e8b1 | multi-session | 0 of 3 | 1 of 3 | other notes |
| b46e15ed | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 2 of 3 | other notes |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 2 of 3 | other notes |
