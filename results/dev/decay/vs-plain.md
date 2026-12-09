# decay against plain

- Questions: 100
- Questions that got other notes than plain: 82
- Questions that got the same notes in another order: 18
- Questions that got exactly the same notes: 0

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is this
version's score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | decay | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.500 | **-0.333** | -0.611 to -0.111 | 0 | 4 | 2 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.526 | **-0.090** | -0.205 to +0.026 | 2 | 7 | 17 |
| temporal-reasoning | 27 | 0.741 | 0.704 | **-0.037** | -0.148 to +0.062 | 2 | 3 | 22 |
| knowledge-update | 16 | 0.896 | 0.708 | **-0.188** | -0.396 to +0.000 | 1 | 4 | 11 |
| **Overall** | 100 | 0.773 | 0.690 | **-0.083** | -0.143 to -0.030 | 5 | 18 | 77 |

## Difference by what was forgotten

A question can be in more than one of the first three rows.

| What was forgotten | Questions | plain | decay | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 3 | 0.556 | 0.000 | **-0.556** | -1.000 to +0.000 | 0 | 2 | 1 |
| Evidence wrongly forgotten, replaced by an update | 0 | - | - | - | - | 0 | 0 | 0 |
| Old value forgotten | 9 | 1.000 | 0.778 | **-0.222** | -0.556 to +0.000 | 0 | 2 | 7 |
| Notes forgotten, but no evidence | 6 | 0.722 | 0.667 | **-0.056** | -0.167 to +0.000 | 0 | 1 | 5 |
| Every note still active | 82 | 0.760 | 0.707 | **-0.053** | -0.110 to +0.000 | 5 | 13 | 64 |

## Stale evidence

On the answerable knowledge-update questions: the share, and in brackets the number, where a note
from an evidence message of an evidence chat before the latest one, which holds the old value, is
among the notes returned.

| Version | Questions | Stale evidence returned |
| --- | ---: | ---: |
| plain | 15 | 0.933 (14) |
| decay | 15 | 0.333 (5) |

- No longer returned with decay: `031748ae`, `06db6396`, `08e075c7`, `59524333`, `603deb26`, `b01defab`, `c4ea545c`, `e61a7584`, `f9e8c073`
- Returned only with decay: none
- Old value replaced with decay, counted by note: none

## Every question whose score changed

| Question | Kind | plain | decay | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 00ca467f | multi-session | 3 of 3 | 0 of 3 | other notes |
| 031748ae | knowledge-update | 3 of 3 | 0 of 3 | other notes |
| 0977f2af | knowledge-update | 3 of 3 | 0 of 3 | other notes |
| c4ea545c | knowledge-update | 3 of 3 | 0 of 3 | other notes |
| caf03d32 | single-session-preference | 3 of 3 | 0 of 3 | other notes |
| gpt4_4ef30696 | temporal-reasoning | 3 of 3 | 0 of 3 | other notes |
| 92a0aa75 | multi-session | 3 of 3 | 1 of 3 | other notes |
| b46e15ed | temporal-reasoning | 2 of 3 | 0 of 3 | other notes |
| 09ba9854_abs | multi-session | 1 of 3 | 0 of 3 | another order |
| 0edc2aef | single-session-preference | 2 of 3 | 1 of 3 | other notes |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | other notes |
| 85fa3a3f | multi-session | 3 of 3 | 2 of 3 | other notes |
| 9ee3ecd6 | multi-session | 1 of 3 | 0 of 3 | other notes |
| a2f3aa27 | knowledge-update | 1 of 3 | 0 of 3 | other notes |
| a89d7624 | single-session-preference | 3 of 3 | 2 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| gpt4_194be4b3 | multi-session | 2 of 3 | 1 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 0 of 3 | another order |
| 031748ae_abs | knowledge-update | 0 of 3 | 1 of 3 | other notes |
| e25c3b8d | multi-session | 0 of 3 | 1 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 3 of 3 | other notes |
| 3a704032 | multi-session | 1 of 3 | 3 of 3 | other notes |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 2 of 3 | another order |
