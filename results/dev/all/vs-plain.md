# all against plain

- Questions: 100
- Questions that got other notes than plain: 98
- Questions that got the same notes in another order: 2
- Questions that got exactly the same notes: 0

## Difference in accuracy

A question's score is the share of its three reads judged right. The difference is this
version's score minus plain's. Its 95% range comes from 10,000 bootstrap resamples of the
questions, with a fixed seed. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | all | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.667 | **-0.167** | -0.278 to -0.056 | 0 | 3 | 3 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.564 | **-0.051** | -0.141 to +0.000 | 0 | 2 | 24 |
| temporal-reasoning | 27 | 0.741 | 0.741 | **+0.000** | -0.136 to +0.136 | 4 | 4 | 19 |
| knowledge-update | 16 | 0.896 | 0.771 | **-0.125** | -0.333 to +0.062 | 1 | 3 | 12 |
| **Overall** | 100 | 0.773 | 0.730 | **-0.043** | -0.100 to +0.010 | 5 | 12 | 83 |

## Difference by what was forgotten

A question can be in more than one of the first three rows.

| What was forgotten | Questions | plain | all | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten, no note left | 3 | 0.556 | 0.000 | **-0.556** | -1.000 to +0.000 | 0 | 2 | 1 |
| Evidence wrongly forgotten, replaced by an update | 0 | - | - | - | - | 0 | 0 | 0 |
| Old value forgotten | 9 | 1.000 | 0.778 | **-0.222** | -0.556 to +0.000 | 0 | 2 | 7 |
| Notes forgotten, but no evidence | 84 | 0.754 | 0.746 | **-0.008** | -0.056 to +0.040 | 5 | 8 | 71 |
| Every note still active | 4 | 0.833 | 0.833 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 4 |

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
- Old value replaced with all, counted by note: `06db6396`

## Every question whose score changed

| Question | Kind | plain | all | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 031748ae | knowledge-update | 3 of 3 | 0 of 3 | other notes |
| 92a0aa75 | multi-session | 3 of 3 | 0 of 3 | other notes |
| c4ea545c | knowledge-update | 3 of 3 | 0 of 3 | other notes |
| gpt4_4ef30696 | temporal-reasoning | 3 of 3 | 0 of 3 | other notes |
| 0977f2af | knowledge-update | 3 of 3 | 1 of 3 | other notes |
| b46e15ed | temporal-reasoning | 2 of 3 | 0 of 3 | other notes |
| 0edc2aef | single-session-preference | 2 of 3 | 1 of 3 | other notes |
| 9ee3ecd6 | multi-session | 1 of 3 | 0 of 3 | other notes |
| a89d7624 | single-session-preference | 3 of 3 | 2 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| gpt4_1e4a8aec | temporal-reasoning | 2 of 3 | 1 of 3 | other notes |
| gpt4_2655b836 | temporal-reasoning | 3 of 3 | 2 of 3 | other notes |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 1 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 2 of 3 | other notes |
| 031748ae_abs | knowledge-update | 0 of 3 | 2 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 3 of 3 | other notes |
| eac54add | temporal-reasoning | 0 of 3 | 3 of 3 | other notes |
