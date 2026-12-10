# tuning/reinforce against reinforce

- Questions: 100
- Questions that got other notes than reinforce: 21
- Questions that got the same notes in another order: 31
- Questions that got exactly the same notes: 48

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is tuning/reinforce's
score minus reinforce's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | reinforce | tuning/reinforce | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.667 | 0.778 | **+0.111** | +0.000 to +0.222 | 2 | 0 | 4 |
| single-session-assistant | 11 | 0.727 | 0.697 | **-0.030** | -0.091 to +0.000 | 0 | 1 | 10 |
| multi-session | 26 | 0.538 | 0.564 | **+0.026** | -0.077 to +0.128 | 4 | 3 | 19 |
| temporal-reasoning | 27 | 0.716 | 0.778 | **+0.062** | -0.025 to +0.173 | 4 | 2 | 21 |
| knowledge-update | 16 | 0.854 | 0.917 | **+0.062** | +0.000 to +0.125 | 3 | 0 | 13 |
| **Overall** | 100 | 0.730 | 0.767 | **+0.037** | -0.003 to +0.080 | 13 | 6 | 81 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| reinforce | 15 | 0.933 (14) |
| tuning/reinforce | 15 | 0.933 (14) |

- No longer returned with tuning/reinforce: none
- Returned only with tuning/reinforce: none
- Old value replaced with tuning/reinforce, counted by note: none

## Every question whose score changed

| Question | Kind | reinforce | tuning/reinforce | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| gpt4_194be4b3 | multi-session | 2 of 3 | 0 of 3 | another order |
| 09ba9854_abs | multi-session | 1 of 3 | 0 of 3 | another order |
| 370a8ff4 | temporal-reasoning | 1 of 3 | 0 of 3 | the same |
| 3a704032 | multi-session | 3 of 3 | 2 of 3 | other notes |
| 8464fc84 | single-session-assistant | 3 of 3 | 2 of 3 | another order |
| gpt4_7de946e7 | temporal-reasoning | 3 of 3 | 2 of 3 | another order |
| 031748ae_abs | knowledge-update | 0 of 3 | 1 of 3 | another order |
| 0977f2af | knowledge-update | 2 of 3 | 3 of 3 | other notes |
| 0edc2aef | single-session-preference | 1 of 3 | 2 of 3 | the same |
| 51c32626 | multi-session | 0 of 3 | 1 of 3 | the same |
| 7405e8b1 | multi-session | 0 of 3 | 1 of 3 | another order |
| 8c18457d | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| a2f3aa27 | knowledge-update | 0 of 3 | 1 of 3 | the same |
| a89d7624 | single-session-preference | 2 of 3 | 3 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 0 of 3 | 1 of 3 | the same |
| 85fa3a3f | multi-session | 0 of 3 | 2 of 3 | the same |
| 92a0aa75 | multi-session | 0 of 3 | 2 of 3 | the same |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 2 of 3 | the same |
| b46e15ed | temporal-reasoning | 0 of 3 | 3 of 3 | other notes |
