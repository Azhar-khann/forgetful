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
| single-session-preference | 6 | 0.833 | 0.722 | **-0.111** | -0.222 to +0.000 | 0 | 2 | 4 |
| single-session-assistant | 11 | 0.727 | 0.758 | **+0.030** | +0.000 to +0.091 | 1 | 0 | 10 |
| multi-session | 26 | 0.615 | 0.564 | **-0.051** | -0.167 to +0.064 | 2 | 5 | 19 |
| temporal-reasoning | 27 | 0.741 | 0.778 | **+0.037** | -0.049 to +0.123 | 3 | 1 | 23 |
| knowledge-update | 16 | 0.896 | 0.875 | **-0.021** | -0.062 to +0.000 | 0 | 1 | 15 |
| **Overall** | 100 | 0.773 | 0.763 | **-0.010** | -0.050 to +0.030 | 6 | 9 | 85 |

## Every question whose score changed

| Question | Kind | plain | reinforce | Notes returned |
| --- | ---: | ---: | ---: | ---: |
| 85fa3a3f | multi-session | 3 of 3 | 1 of 3 | another order |
| 92a0aa75 | multi-session | 3 of 3 | 1 of 3 | other notes |
| a3045048 | temporal-reasoning | 3 of 3 | 1 of 3 | other notes |
| gpt4_194be4b3 | multi-session | 2 of 3 | 0 of 3 | other notes |
| 51c32626 | multi-session | 1 of 3 | 0 of 3 | other notes |
| a2f3aa27 | knowledge-update | 1 of 3 | 0 of 3 | other notes |
| a89d7624 | single-session-preference | 3 of 3 | 2 of 3 | other notes |
| d6233ab6 | single-session-preference | 1 of 3 | 0 of 3 | other notes |
| gpt4_59c863d7 | multi-session | 3 of 3 | 2 of 3 | other notes |
| 778164c6 | single-session-assistant | 0 of 3 | 1 of 3 | other notes |
| gpt4_65aabe59 | temporal-reasoning | 0 of 3 | 1 of 3 | other notes |
| 2a1811e2 | temporal-reasoning | 1 of 3 | 3 of 3 | other notes |
| 3a704032 | multi-session | 1 of 3 | 3 of 3 | other notes |
| 7405e8b1 | multi-session | 0 of 3 | 2 of 3 | other notes |
| gpt4_9a159967 | temporal-reasoning | 1 of 3 | 3 of 3 | other notes |
