# decay-half-life-84 against decay

- Questions: 100
- Questions that got other notes than decay: 80
- Questions that got the same notes in another order: 20
- Questions that got exactly the same notes: 0

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is decay-half-life-84's
score minus decay's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | decay | decay-half-life-84 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.500 | 0.611 | **+0.111** | -0.167 to +0.500 | 1 | 1 | 4 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.526 | 0.590 | **+0.064** | -0.013 to +0.141 | 6 | 2 | 18 |
| temporal-reasoning | 27 | 0.704 | 0.778 | **+0.074** | -0.037 to +0.210 | 4 | 2 | 21 |
| knowledge-update | 16 | 0.708 | 0.854 | **+0.146** | +0.000 to +0.312 | 3 | 0 | 13 |
| **Overall** | 100 | 0.690 | 0.757 | **+0.067** | +0.017 to +0.120 | 14 | 5 | 81 |

## Difference by what was forgotten

What decay-half-life-84 forgot. A question can be in more than one of the first three rows.

| What was forgotten | Questions | decay | decay-half-life-84 | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 1 | 0.000 | 0.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 1 |
| Evidence wrongly forgotten, replaced by an update | 0 | - | - | - | - | 0 | 0 | 0 |
| Old value forgotten | 0 | - | - | - | - | 0 | 0 | 0 |
| Notes forgotten, but no evidence | 1 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 1 |
| Every note still active | 98 | 0.694 | 0.762 | **+0.068** | +0.017 to +0.126 | 14 | 5 | 79 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| decay | 15 | 0.333 (5) |
| decay-half-life-84 | 15 | 0.933 (14) |

- No longer returned with decay-half-life-84: none
- Returned only with decay-half-life-84: `031748ae`, `06db6396`, `08e075c7`, `59524333`, `603deb26`, `b01defab`, `c4ea545c`, `e61a7584`, `f9e8c073`
- Old value replaced with decay-half-life-84, counted by note: none

## Every question whose score changed

| Question | Kind | decay | decay-half-life-84 | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| gpt4_65aabe59 | temporal-reasoning | 2 of 3 | 0 of 3 | another order |
| 0edc2aef | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 0 of 3 | another order |
| 85fa3a3f | multi-session | 2 of 3 | 1 of 3 | other notes |
| e25c3b8d | multi-session | 1 of 3 | 0 of 3 | other notes |
| 0977f2af | knowledge-update | 0 of 3 | 1 of 3 | other notes |
| 09ba9854_abs | multi-session | 0 of 3 | 1 of 3 | another order |
| 73d42213 | multi-session | 0 of 3 | 1 of 3 | other notes |
| 7405e8b1 | multi-session | 0 of 3 | 1 of 3 | other notes |
| 92a0aa75 | multi-session | 1 of 3 | 2 of 3 | other notes |
| eac54add | temporal-reasoning | 0 of 3 | 1 of 3 | other notes |
| gpt4_194be4b3 | multi-session | 1 of 3 | 2 of 3 | other notes |
| 9ee3ecd6 | multi-session | 0 of 3 | 2 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 0 of 3 | 2 of 3 | another order |
| 031748ae | knowledge-update | 0 of 3 | 3 of 3 | other notes |
| b46e15ed | temporal-reasoning | 0 of 3 | 3 of 3 | other notes |
| c4ea545c | knowledge-update | 0 of 3 | 3 of 3 | other notes |
| caf03d32 | single-session-preference | 0 of 3 | 3 of 3 | other notes |
| gpt4_4ef30696 | temporal-reasoning | 0 of 3 | 3 of 3 | other notes |
