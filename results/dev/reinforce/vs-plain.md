# reinforce against plain

- Questions: 100
- Questions that got other notes than plain: 98
- Questions that got the same notes in another order: 2
- Questions that got exactly the same notes: 0

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is this
version's score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | reinforce | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.667 | **-0.167** | -0.278 to -0.056 | 0 | 3 | 3 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.538 | **-0.077** | -0.205 to +0.038 | 1 | 4 | 21 |
| temporal-reasoning | 27 | 0.741 | 0.716 | **-0.025** | -0.111 to +0.049 | 3 | 3 | 21 |
| knowledge-update | 16 | 0.896 | 0.854 | **-0.042** | -0.104 to +0.000 | 0 | 2 | 14 |
| **Overall** | 100 | 0.773 | 0.730 | **-0.043** | -0.087 to -0.003 | 4 | 12 | 84 |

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
| 85fa3a3f | multi-session | 3 of 3 | 0 of 3 | another order |
| 92a0aa75 | multi-session | 3 of 3 | 0 of 3 | other notes |
| b46e15ed | temporal-reasoning | 2 of 3 | 0 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 0 of 3 | other notes |
| 0977f2af | knowledge-update | 3 of 3 | 2 of 3 | other notes |
| 0edc2aef | single-session-preference | 2 of 3 | 1 of 3 | other notes |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | other notes |
| 8c18457d | temporal-reasoning | 3 of 3 | 2 of 3 | other notes |
| 9ee3ecd6 | multi-session | 1 of 3 | 0 of 3 | other notes |
| a2f3aa27 | knowledge-update | 1 of 3 | 0 of 3 | other notes |
| a89d7624 | single-session-preference | 3 of 3 | 2 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 2 of 3 | other notes |
| 370a8ff4 | temporal-reasoning | 0 of 3 | 1 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 2 of 3 | other notes |
| 3a704032 | multi-session | 1 of 3 | 3 of 3 | other notes |
