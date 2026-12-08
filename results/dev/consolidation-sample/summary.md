# Consolidation sample

Every day's new notes in four development memories of plain, each with up to 10 older notes of
similarity 0.6 or more, labelled by `gpt-6-luna` once at effort none and once at effort low. No note
was changed.

| Memory | Kind | Days | Notes | Notes with candidates | Pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| q_61c026584f88__plain | knowledge-update | 24 | 632 | 474 | 1300 |
| q_275ca884cc41__plain | knowledge-update | 40 | 687 | 532 | 1585 |
| q_0663852a7025__plain | multi-session | 1 | 691 | 550 | 1786 |
| q_8137f558a4cf__plain | temporal-reasoning | 1 | 572 | 420 | 1048 |

## Labels

| Label | Effort none | Effort low |
| --- | ---: | ---: |
| SAME | 361 | 74 |
| UPDATES | 95 | 34 |
| REMOVES | 0 | 1 |
| UNRELATED | 5,263 | 5,610 |

## Agreement

- Of all 5,719 pairs, the two efforts give 5,288 the same label (92.5%).
- Of the 493 pairs that at least one effort lists, they agree on 62 (12.6%).

|  | low: SAME | low: UPDATES | low: REMOVES | low: UNRELATED |
| --- | ---: | ---: | ---: | ---: |
| none: SAME | 45 | 3 | 0 | 313 |
| none: UPDATES | 6 | 17 | 1 | 71 |
| none: REMOVES | 0 | 0 | 0 | 0 |
| none: UNRELATED | 23 | 14 | 0 | 5,226 |

## Similarity of the pairs with a relation

|  | Pairs | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME, effort none | 361 | 0.64 | 0.73 | 0.83 |
| SAME, effort low | 74 | 0.65 | 0.77 | 0.86 |
| UPDATES, effort none | 95 | 0.63 | 0.73 | 0.86 |
| UPDATES, effort low | 34 | 0.67 | 0.75 | 0.83 |
| REMOVES, effort none | 0 | - | - | - |
| REMOVES, effort low | 1 | 0.71 | 0.71 | 0.71 |

## Cost of the sample

"Asked again" counts the calls made because an answer failed the check. Reasoning tokens are part
of the output tokens.

| Effort, memory | Calls | Asked again | Input tokens | Output tokens | Reasoning | Cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| none, q_61c026584f88__plain | 67 | 0 | 120,486 | 4,777 | 0 | $0.0144 |
| none, q_275ca884cc41__plain | 86 | 2 | 145,619 | 4,185 | 0 | $0.0167 |
| none, q_0663852a7025__plain | 69 | 0 | 147,899 | 5,799 | 0 | $0.0177 |
| none, q_8137f558a4cf__plain | 53 | 0 | 98,525 | 3,369 | 0 | $0.0115 |
| **none, all four** | 275 | 2 | 512,529 | 18,130 | 0 | $0.0603 |
| low, q_61c026584f88__plain | 67 | 0 | 120,486 | 16,065 | 13,766 | $0.0201 |
| low, q_275ca884cc41__plain | 84 | 0 | 140,999 | 17,137 | 14,998 | $0.0227 |
| low, q_0663852a7025__plain | 69 | 0 | 147,899 | 17,355 | 15,062 | $0.0235 |
| low, q_8137f558a4cf__plain | 53 | 0 | 98,525 | 14,143 | 12,853 | $0.0169 |
| **low, all four** | 273 | 0 | 507,909 | 64,700 | 56,679 | $0.0831 |

## Estimated cost of consolidation

| Run | Effort none | Effort low |
| --- | ---: | ---: |
| One development run of `consolidate`, 100 questions | $1.43 | $1.97 |
| The two test runs, `consolidate` and `all`, 400 questions each | $11.46 | $15.80 |

The sample's cost per pair, times the pairs of all 100 development memories: 135,813, in
6,637 calls. (The sample has 5,719 pairs, in 273 calls.) The test runs are eight times that.
It is an upper estimate. In a real run, notes that were merged, replaced, removed or faded are no
longer candidates.
