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
| SAME | 17 | 11 |
| UPDATES | 18 | 11 |
| REMOVES | 0 | 0 |
| UNRELATED | 5,684 | 5,697 |

## Agreement

- Of all 5,719 pairs, the two efforts give 5,662 the same label (99.0%).
- Of the 57 pairs that at least one effort lists, they agree on 0 (0.0%).

|  | low: SAME | low: UPDATES | low: REMOVES | low: UNRELATED |
| --- | ---: | ---: | ---: | ---: |
| none: SAME | 0 | 0 | 0 | 17 |
| none: UPDATES | 0 | 0 | 0 | 18 |
| none: REMOVES | 0 | 0 | 0 | 0 |
| none: UNRELATED | 11 | 11 | 0 | 5,662 |

## Similarity of the pairs with a relation

|  | Pairs | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME, effort none | 17 | 0.64 | 0.70 | 0.76 |
| SAME, effort low | 11 | 0.66 | 0.72 | 0.93 |
| UPDATES, effort none | 18 | 0.64 | 0.72 | 0.81 |
| UPDATES, effort low | 11 | 0.66 | 0.80 | 0.84 |
| REMOVES, effort none | 0 | - | - | - |
| REMOVES, effort low | 0 | - | - | - |

## Cost of the sample

"Asked again" counts the calls made because an answer failed the check. Reasoning tokens are part
of the output tokens.

| Effort, memory | Calls | Asked again | Input tokens | Output tokens | Reasoning | Cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| none, q_61c026584f88__plain | 67 | 0 | 102,138 | 1,291 | 0 | $0.0109 |
| none, q_275ca884cc41__plain | 84 | 0 | 119,549 | 975 | 0 | $0.0124 |
| none, q_0663852a7025__plain | 69 | 0 | 117,088 | 849 | 0 | $0.0121 |
| none, q_8137f558a4cf__plain | 53 | 0 | 85,257 | 819 | 0 | $0.0089 |
| **none, all four** | 273 | 0 | 424,032 | 3,934 | 0 | $0.0444 |
| low, q_61c026584f88__plain | 67 | 0 | 102,138 | 21,497 | 20,214 | $0.0210 |
| low, q_275ca884cc41__plain | 84 | 0 | 119,549 | 22,065 | 20,660 | $0.0230 |
| low, q_0663852a7025__plain | 69 | 0 | 117,088 | 23,486 | 22,000 | $0.0235 |
| low, q_8137f558a4cf__plain | 53 | 0 | 85,257 | 17,645 | 16,673 | $0.0173 |
| **low, all four** | 273 | 0 | 424,032 | 84,693 | 79,547 | $0.0847 |

## Estimated cost of consolidation

| Run | Effort none | Effort low |
| --- | ---: | ---: |
| One development run of `consolidate`, 100 questions | $1.05 | $2.01 |
| The two test runs, `consolidate` and `all`, 400 questions each | $8.43 | $16.10 |

The sample's cost per pair, times the pairs of all 100 development memories: 135,813, in
6,637 calls. (The sample has 5,719 pairs, in 273 calls.) The test runs are eight times that.
It is an upper estimate. In a real run, notes that were merged, replaced, removed or faded are no
longer candidates.

## Compared with the earlier runs

The earlier runs' files are in `first/` and `second/`. Since the first run, the instructions say
that a pair gets a relation only if nothing that is still true goes missing. Since the second,
every note in a call has one number, so a note cannot be paired with a copy of itself. SAME hides
the new note; UPDATES and REMOVES hide the older one.

|  | First, none | Second, none | Third, none | First, low | Second, low | Third, low |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SAME | 361 | 43 | 17 | 74 | 18 | 11 |
| UPDATES | 95 | 60 | 18 | 34 | 22 | 11 |
| REMOVES | 0 | 0 | 0 | 1 | 0 | 0 |
| **All three** | 456 | 103 | 35 | 109 | 40 | 22 |
| Notes it would hide, of 2,582 | 368 | 94 | 29 | 95 | 39 | 22 |
| Answers asked for again | 2 | 0 | 0 | 0 | 3 | 0 |

### Why answers were asked for again

The reasons were not recorded in the first and second runs.

No answer of a later run failed the check.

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
| Second | none | UPDATES | 132653 | 131315 | **131315** | The user remains a Senior Software Engineer; the new note updates the role from new to enjoyed for a while. |
| Third | none | UPDATES | 132653 | 131315 | **131315** | The user is still a Senior Software Engineer; the newer note says they have enjoyed the role for a while. |
| Third | none | UPDATES | 132654 | 131315 | **131315** | Team size is updated from four to five; the newer note retains the leadership role and adds enthusiasm. |
| First | low | UPDATES | 132652 | 131317 | **131317** | The newer note gives a six-person count for the team outing, replacing the earlier total of five. |
| First | low | UPDATES | 132653 | 131315 | **131315** | The newer note updates the earlier description of the Senior Software Engineer role as new. |
| First | low | UPDATES | 132654 | 131315 | **131315** | The newer note gives a team size of five engineers, replacing the earlier size of four. |
| First | low | SAME | 132654 | 132653 | **132654** | Both notes say the user is enjoying their work experience in the Senior Software Engineer role. |
| Second | low | none |  |  |  |  |
| Third | low | none |  |  |  |  |

The other notes in the table:

- 132652: On 2023-10-24 the user said they were planning an outdoor team outing for six people.
- 132653: On 2023-10-24 the user said they work as a Senior Software Engineer and have been enjoying the role for a while.
