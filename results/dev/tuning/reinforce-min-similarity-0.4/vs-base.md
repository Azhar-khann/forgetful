# reinforce-min-similarity-0.4 against reinforce

- Questions: 100
- Questions that got other notes than reinforce: 96
- Questions that got the same notes in another order: 4
- Questions that got exactly the same notes: 0

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is reinforce-min-similarity-0.4's
score minus reinforce's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | reinforce | reinforce-min-similarity-0.4 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.778 | 0.667 | **-0.111** | -0.333 to +0.000 | 0 | 1 | 5 |
| single-session-assistant | 11 | 0.697 | 0.727 | **+0.030** | +0.000 to +0.091 | 1 | 0 | 10 |
| multi-session | 26 | 0.564 | 0.577 | **+0.013** | -0.064 to +0.090 | 3 | 3 | 20 |
| temporal-reasoning | 27 | 0.778 | 0.790 | **+0.012** | -0.025 to +0.049 | 2 | 1 | 24 |
| knowledge-update | 16 | 0.917 | 0.896 | **-0.021** | -0.083 to +0.042 | 1 | 2 | 13 |
| **Overall** | 100 | 0.767 | 0.767 | **+0.000** | -0.030 to +0.030 | 7 | 7 | 86 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| reinforce | 15 | 0.933 (14) |
| reinforce-min-similarity-0.4 | 15 | 0.933 (14) |

- No longer returned with reinforce-min-similarity-0.4: none
- Returned only with reinforce-min-similarity-0.4: none
- Old value replaced with reinforce-min-similarity-0.4, counted by note: none

## Every question whose score changed

| Question | Kind | reinforce | reinforce-min-similarity-0.4 | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 0edc2aef | single-session-preference | 2 of 3 | 0 of 3 | other notes |
| 0977f2af | knowledge-update | 3 of 3 | 2 of 3 | other notes |
| 3a704032 | multi-session | 2 of 3 | 1 of 3 | other notes |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | other notes |
| 92a0aa75 | multi-session | 2 of 3 | 1 of 3 | other notes |
| f9e8c073 | knowledge-update | 3 of 3 | 2 of 3 | other notes |
| gpt4_65aabe59 | temporal-reasoning | 2 of 3 | 1 of 3 | other notes |
| 031748ae_abs | knowledge-update | 1 of 3 | 2 of 3 | other notes |
| 09ba9854_abs | multi-session | 0 of 3 | 1 of 3 | another order |
| 8464fc84 | single-session-assistant | 2 of 3 | 3 of 3 | other notes |
| 85fa3a3f | multi-session | 2 of 3 | 3 of 3 | another order |
| gpt4_7de946e7 | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| gpt4_194be4b3 | multi-session | 0 of 3 | 2 of 3 | other notes |
