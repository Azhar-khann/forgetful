# all against plain

- Questions: 100
- Questions that got other notes than plain: 99
- Questions that got the same notes in another order: 1
- Questions that got exactly the same notes: 0

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is all's
score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | all | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.667 | **-0.167** | -0.389 to +0.000 | 0 | 2 | 4 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | -0.091 to +0.091 | 1 | 1 | 9 |
| multi-session | 26 | 0.615 | 0.590 | **-0.026** | -0.141 to +0.077 | 3 | 4 | 19 |
| temporal-reasoning | 27 | 0.741 | 0.716 | **-0.025** | -0.148 to +0.086 | 4 | 4 | 19 |
| knowledge-update | 16 | 0.896 | 0.750 | **-0.146** | -0.333 to +0.021 | 1 | 3 | 12 |
| **Overall** | 100 | 0.773 | 0.727 | **-0.047** | -0.103 to +0.007 | 9 | 14 | 77 |

## Difference by what was forgotten

What all forgot. A question can be in more than one of the first three rows.

| What was forgotten | Questions | plain | all | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 3 | 0.556 | 0.000 | **-0.556** | -1.000 to +0.000 | 0 | 2 | 1 |
| Evidence wrongly forgotten, replaced by an update | 1 | 0.000 | 0.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 1 |
| Old value forgotten | 9 | 1.000 | 0.778 | **-0.222** | -0.556 to +0.000 | 0 | 2 | 7 |
| Notes forgotten, but no evidence | 84 | 0.766 | 0.758 | **-0.008** | -0.056 to +0.040 | 9 | 9 | 66 |
| Every note still active | 3 | 0.778 | 0.667 | **-0.111** | -0.333 to +0.000 | 0 | 1 | 2 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| plain | 15 | 0.933 (14) |
| all | 15 | 0.333 (5) |

- No longer returned with all: `031748ae`, `06db6396`, `08e075c7`, `59524333`, `603deb26`, `b01defab`, `c4ea545c`, `e61a7584`, `f9e8c073`
- Returned only with all: none
- Old value replaced with all, counted by note: none

## Every question whose score changed

| Question | Kind | plain | all | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 031748ae | knowledge-update | 3 of 3 | 0 of 3 | other notes |
| 92a0aa75 | multi-session | 3 of 3 | 0 of 3 | other notes |
| c4ea545c | knowledge-update | 3 of 3 | 0 of 3 | other notes |
| gpt4_4ef30696 | temporal-reasoning | 3 of 3 | 0 of 3 | other notes |
| 0977f2af | knowledge-update | 3 of 3 | 1 of 3 | other notes |
| 0edc2aef | single-session-preference | 2 of 3 | 0 of 3 | other notes |
| b46e15ed | temporal-reasoning | 2 of 3 | 0 of 3 | other notes |
| 09ba9854_abs | multi-session | 1 of 3 | 0 of 3 | other notes |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | other notes |
| 8464fc84 | single-session-assistant | 3 of 3 | 2 of 3 | other notes |
| 9ee3ecd6 | multi-session | 1 of 3 | 0 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| gpt4_7de946e7 | temporal-reasoning | 3 of 3 | 2 of 3 | other notes |
| gpt4_98f46fc6 | temporal-reasoning | 3 of 3 | 2 of 3 | other notes |
| 031748ae_abs | knowledge-update | 0 of 3 | 1 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 2 of 3 | other notes |
| 7405e8b1 | multi-session | 0 of 3 | 1 of 3 | other notes |
| 778164c6 | single-session-assistant | 0 of 3 | 1 of 3 | other notes |
| gpt4_194be4b3 | multi-session | 2 of 3 | 3 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 1 of 3 | other notes |
| 3a704032 | multi-session | 1 of 3 | 3 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 3 of 3 | other notes |
