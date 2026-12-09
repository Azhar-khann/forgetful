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
| SAME | 43 | 18 |
| UPDATES | 60 | 22 |
| REMOVES | 0 | 0 |
| UNRELATED | 5,616 | 5,679 |

## Agreement

- Of all 5,719 pairs, the two efforts give 5,608 the same label (98.1%).
- Of the 126 pairs that at least one effort lists, they agree on 15 (11.9%).

|  | low: SAME | low: UPDATES | low: REMOVES | low: UNRELATED |
| --- | ---: | ---: | ---: | ---: |
| none: SAME | 6 | 1 | 0 | 36 |
| none: UPDATES | 1 | 9 | 0 | 50 |
| none: REMOVES | 0 | 0 | 0 | 0 |
| none: UNRELATED | 11 | 12 | 0 | 5,593 |

## Similarity of the pairs with a relation

|  | Pairs | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME, effort none | 43 | 0.63 | 0.72 | 0.85 |
| SAME, effort low | 18 | 0.63 | 0.78 | 0.87 |
| UPDATES, effort none | 60 | 0.66 | 0.77 | 0.87 |
| UPDATES, effort low | 22 | 0.63 | 0.75 | 0.84 |
| REMOVES, effort none | 0 | - | - | - |
| REMOVES, effort low | 0 | - | - | - |

## Cost of the sample

"Asked again" counts the calls made because an answer failed the check. Reasoning tokens are part
of the output tokens.

| Effort, memory | Calls | Asked again | Input tokens | Output tokens | Reasoning | Cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| none, q_61c026584f88__plain | 67 | 0 | 139,112 | 1,699 | 0 | $0.0148 |
| none, q_275ca884cc41__plain | 84 | 0 | 164,351 | 1,873 | 0 | $0.0174 |
| none, q_0663852a7025__plain | 69 | 0 | 167,081 | 1,589 | 0 | $0.0175 |
| none, q_8137f558a4cf__plain | 53 | 0 | 113,259 | 1,248 | 0 | $0.0119 |
| **none, all four** | 273 | 0 | 583,803 | 6,409 | 0 | $0.0616 |
| low, q_61c026584f88__plain | 67 | 0 | 139,112 | 17,104 | 15,833 | $0.0225 |
| low, q_275ca884cc41__plain | 84 | 0 | 164,351 | 16,711 | 14,748 | $0.0248 |
| low, q_0663852a7025__plain | 72 | 3 | 178,256 | 18,371 | 16,619 | $0.0270 |
| low, q_8137f558a4cf__plain | 53 | 0 | 113,259 | 13,530 | 12,466 | $0.0181 |
| **low, all four** | 276 | 3 | 594,978 | 65,716 | 59,666 | $0.0924 |

## Estimated cost of consolidation

| Run | Effort none | Effort low |
| --- | ---: | ---: |
| One development run of `consolidate`, 100 questions | $1.46 | $2.19 |
| The two test runs, `consolidate` and `all`, 400 questions each | $11.70 | $17.55 |

The sample's cost per pair, times the pairs of all 100 development memories: 135,813, in
6,637 calls. (The sample has 5,719 pairs, in 273 calls.) The test runs are eight times that.
It is an upper estimate. In a real run, notes that were merged, replaced, removed or faded are no
longer candidates.

## Compared with the first run

The first run's files are in `first/`. Since then the instructions say that a pair gets a relation
only if nothing that is still true goes missing. SAME hides the new note; UPDATES and REMOVES hide
the older one.

|  | First, none | Now, none | First, low | Now, low |
| --- | ---: | ---: | ---: | ---: |
| SAME | 361 | 43 | 74 | 18 |
| UPDATES | 95 | 60 | 34 | 22 |
| REMOVES | 0 | 0 | 1 | 0 |
| **All three** | 456 | 103 | 109 | 40 |
| Notes it would hide, of 2,582 | 368 | 94 | 95 | 39 |

### The team size in q_61c026584f88__plain

Its question asks how many engineers the user led at first, and how many now. The notes that say so:

- 131315: On 2023-05-11 the user said they are a Senior Software Engineer in a new role and lead a team of 4 engineers, including themself.
- 131317: On 2023-05-11 the user planned a team outing for 4 engineers, including themself, and manager Rachel, for a total of 5 attendees.
- 132654: On 2023-10-24 the user said they lead a team of five engineers, are excited to see them grow under their guidance, and have found the experience great so far.

Every label on these notes. A number in bold is one of them that would be hidden.

| Run | Effort | Relation | New note | Older note | Hides | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| First | none | UPDATES | 132653 | 131315 | **131315** | The user still works as a Senior Software Engineer, but the newer note says they have enjoyed the role for a while. |
| First | none | UPDATES | 132654 | 131315 | **131315** | The team size is updated from four engineers including the user to five engineers. |
| First | none | SAME | 132654 | 132653 | **132654** | Both say the user has been enjoying their Senior Software Engineer role. |
| Now | none | UPDATES | 132653 | 131315 | **131315** | The user remains a Senior Software Engineer; the new note updates the role from new to enjoyed for a while. |
| First | low | UPDATES | 132652 | 131317 | **131317** | The newer note gives a six-person count for the team outing, replacing the earlier total of five. |
| First | low | UPDATES | 132653 | 131315 | **131315** | The newer note updates the earlier description of the Senior Software Engineer role as new. |
| First | low | UPDATES | 132654 | 131315 | **131315** | The newer note gives a team size of five engineers, replacing the earlier size of four. |
| First | low | SAME | 132654 | 132653 | **132654** | Both notes say the user is enjoying their work experience in the Senior Software Engineer role. |
| Now | low | none |  |  |  |  |

The other notes in the table:

- 132652: On 2023-10-24 the user said they were planning an outdoor team outing for six people.
- 132653: On 2023-10-24 the user said they work as a Senior Software Engineer and have been enjoying the role for a while.
