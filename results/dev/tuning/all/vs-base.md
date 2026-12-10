# tuning/all against all

- Questions: 100
- Questions that got other notes than all: 32
- Questions that got the same notes in another order: 32
- Questions that got exactly the same notes: 36

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is tuning/all's
score minus all's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | all | tuning/all | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.667 | 0.667 | **+0.000** | -0.167 to +0.167 | 1 | 1 | 4 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | -0.091 to +0.091 | 1 | 1 | 9 |
| multi-session | 26 | 0.564 | 0.590 | **+0.026** | -0.038 to +0.103 | 3 | 2 | 21 |
| temporal-reasoning | 27 | 0.741 | 0.716 | **-0.025** | -0.136 to +0.074 | 3 | 4 | 20 |
| knowledge-update | 16 | 0.771 | 0.750 | **-0.021** | -0.062 to +0.000 | 0 | 1 | 15 |
| **Overall** | 100 | 0.730 | 0.727 | **-0.003** | -0.040 to +0.033 | 8 | 9 | 83 |

## Difference by what was forgotten

What tuning/all forgot. A question can be in more than one of the first three rows.

| What was forgotten | Questions | all | tuning/all | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 3 | 0.000 | 0.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 3 |
| Evidence wrongly forgotten, replaced by an update | 1 | 0.000 | 0.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 1 |
| Old value forgotten | 9 | 0.778 | 0.778 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 9 |
| Notes forgotten, but no evidence | 84 | 0.758 | 0.758 | **+0.000** | -0.044 to +0.044 | 8 | 8 | 68 |
| Every note still active | 3 | 0.778 | 0.667 | **-0.111** | -0.333 to +0.000 | 0 | 1 | 2 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| all | 15 | 0.333 (5) |
| tuning/all | 15 | 0.333 (5) |

- No longer returned with tuning/all: none
- Returned only with tuning/all: none
- Old value replaced with tuning/all, counted by note: none

## Every question whose score changed

| Question | Kind | all | tuning/all | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| eac54add | temporal-reasoning | 3 of 3 | 0 of 3 | the same |
| 031748ae_abs | knowledge-update | 2 of 3 | 1 of 3 | other notes |
| 09ba9854_abs | multi-session | 1 of 3 | 0 of 3 | another order |
| 0edc2aef | single-session-preference | 1 of 3 | 0 of 3 | another order |
| 2a1811e2 | temporal-reasoning | 3 of 3 | 2 of 3 | the same |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | another order |
| 8464fc84 | single-session-assistant | 3 of 3 | 2 of 3 | the same |
| gpt4_7de946e7 | temporal-reasoning | 3 of 3 | 2 of 3 | another order |
| gpt4_98f46fc6 | temporal-reasoning | 3 of 3 | 2 of 3 | other notes |
| 7405e8b1 | multi-session | 0 of 3 | 1 of 3 | another order |
| 778164c6 | single-session-assistant | 0 of 3 | 1 of 3 | the same |
| a89d7624 | single-session-preference | 2 of 3 | 3 of 3 | another order |
| gpt4_194be4b3 | multi-session | 2 of 3 | 3 of 3 | another order |
| gpt4_2655b836 | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| 3a704032 | multi-session | 1 of 3 | 3 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 1 of 3 | 3 of 3 | another order |
