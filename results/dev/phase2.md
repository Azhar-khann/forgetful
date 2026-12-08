# Phase 2: decay and reinforcement on the development set

Run on 8 December 2026 on the 100 development questions. Every answer was read three times from
the same notes and judged by `gpt-6-luna`. A question's score is the share of its three reads
judged right, and accuracy is the average of these scores.

- **Decay lowered accuracy,** from 0.773 to 0.690. The difference is -0.083, with a 95% range of
  -0.143 to -0.030.
- **Reinforcement made no measurable difference:** 0.763, a difference of -0.010, with a range of
  -0.050 to +0.030.

Each version's full numbers are in its folder: `plain/`, `decay/` and `reinforce-no-minimum/`.

Task 2.6 later gave reinforcement a minimum similarity and split "wrongly forgotten" in two. Those
results are in the last section. Everything before it describes the runs of task 2.5.

## Accuracy

The average of the three reads:

| Kind | Questions | plain | decay | reinforce |
| --- | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | 0.833 | 0.500 | 0.722 |
| single-session-assistant | 11 | 0.727 | 0.727 | 0.758 |
| multi-session | 26 | 0.615 | 0.526 | 0.564 |
| temporal-reasoning | 27 | 0.741 | 0.704 | 0.778 |
| knowledge-update | 16 | 0.896 | 0.708 | 0.875 |
| **Overall** | 100 | 0.773 | 0.690 | 0.763 |

Each read, over all 100 questions:

| Version | Read 1 | Read 2 | Read 3 | **Average** |
| --- | ---: | ---: | ---: | ---: |
| plain | 0.780 | 0.750 | 0.790 | **0.773** |
| decay | 0.690 | 0.680 | 0.700 | **0.690** |
| reinforce | 0.760 | 0.780 | 0.750 | **0.763** |

## Decay

Difference from plain. Up, down and same count the questions whose score changed.

| Kind | Questions | plain | decay | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.500 | **-0.333** | -0.611 to -0.111 | 0 | 4 | 2 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.526 | **-0.090** | -0.205 to +0.026 | 2 | 7 | 17 |
| temporal-reasoning | 27 | 0.741 | 0.704 | **-0.037** | -0.148 to +0.062 | 2 | 3 | 22 |
| knowledge-update | 16 | 0.896 | 0.708 | **-0.188** | -0.396 to +0.000 | 1 | 4 | 11 |
| **Overall** | 100 | 0.773 | 0.690 | **-0.083** | -0.143 to -0.030 | 5 | 18 | 77 |

### Where the loss comes from

| Questions | How many | Difference | 95% range | Up | Down |
| --- | ---: | ---: | ---: | ---: | ---: |
| An evidence message was forgotten | 12 | -0.306 | -0.556 to -0.083 | 0 | 4 |
| Notes faded, but no evidence was forgotten | 6 | -0.056 | -0.167 to +0.000 | 0 | 1 |
| Nothing faded | 82 | -0.053 | -0.110 to +0.000 | 5 | 13 |

Forgotten evidence explains a little under half of the loss. Most of the rest is in the 82
questions where nothing faded. There decay only changes the ranking, and on average it replaces
2.3 of the 30 notes. That range reaches zero, so this part may be chance.

### Notes faded per question

| Kind | Questions | Total | Active | Faded | Most faded | Questions with any faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 661.0 | 0.0 | 0 | 0 |
| single-session-preference | 6 | 665.3 | 665.3 | 0.0 | 0 | 0 |
| single-session-assistant | 11 | 653.4 | 653.4 | 0.0 | 0 | 0 |
| multi-session | 26 | 638.2 | 638.2 | 0.0 | 0 | 0 |
| temporal-reasoning | 27 | 639.7 | 545.5 | 94.3 | 698 | 8 |
| knowledge-update | 16 | 674.5 | 490.1 | 184.4 | 466 | 10 |
| **Overall** | 100 | 650.9 | 596.0 | 55.0 | 698 | 18 |

Every question with faded notes is temporal-reasoning or knowledge-update. In the other four kinds
the histories last at most 10 days, and an unused note takes 49 days to fade.

In two questions the whole memory faded, so the reader got no notes at all: `370a8ff4` (569 notes)
and `gpt4_4ef30696` (698). Their questions come six and three and a half months after the last chat.
Decay counts calendar days, so a user who is away for two months loses everything.

### Evidence that was wrongly forgotten

16 evidence messages, in 12 of the 94 answerable questions. The last two columns are how many of
the question's three reads were right.

| Question | Kind | Message | Message's date | Last note faded | Question asked | plain | decay |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 370a8ff4 | temporal-reasoning | s19:1 | 2023-01-19 | 2023-03-09 | 2023-10-15 | 0 of 3 | 0 of 3 |
| 370a8ff4 | temporal-reasoning | s45:1 | 2023-04-10 | 2023-05-29 | 2023-10-15 | 0 of 3 | 0 of 3 |
| b46e15ed | temporal-reasoning | s07:1 | 2023-01-30 | 2023-03-20 | 2023-04-18 | 2 of 3 | 0 of 3 |
| b46e15ed | temporal-reasoning | s30:1 | 2023-02-14 | 2023-04-04 | 2023-04-18 | 2 of 3 | 0 of 3 |
| b46e15ed | temporal-reasoning | s43:1 | 2023-02-15 | 2023-04-05 | 2023-04-18 | 2 of 3 | 0 of 3 |
| gpt4_4ef30696 | temporal-reasoning | s09:1 | 2022-01-15 | 2022-03-05 | 2022-05-01 | 3 of 3 | 0 of 3 |
| gpt4_4ef30696 | temporal-reasoning | s37:1 | 2022-01-16 | 2022-03-06 | 2022-05-01 | 3 of 3 | 0 of 3 |
| 031748ae | knowledge-update | s01:11 | 2023-05-11 | 2023-06-28 | 2023-11-10 | 3 of 3 | 0 of 3 |
| 06db6396 | knowledge-update | s04:5 | 2023-08-16 | 2023-10-04 | 2023-11-08 | 3 of 3 | 3 of 3 |
| 08e075c7 | knowledge-update | s05:3 | 2023-06-18 | 2023-08-05 | 2023-09-04 | 3 of 3 | 3 of 3 |
| 59524333 | knowledge-update | s07:5 | 2023-02-11 | 2023-04-01 | 2023-06-06 | 3 of 3 | 3 of 3 |
| 603deb26 | knowledge-update | s03:5 | 2023-08-11 | 2023-09-29 | 2023-12-05 | 3 of 3 | 3 of 3 |
| b01defab | knowledge-update | s04:3 | 2023-01-21 | 2023-03-11 | 2023-04-12 | 3 of 3 | 3 of 3 |
| c4ea545c | knowledge-update | s09:5 | 2023-06-01 | 2023-07-20 | 2023-09-01 | 3 of 3 | 0 of 3 |
| e61a7584 | knowledge-update | s17:11 | 2023-08-11 | 2023-09-29 | 2023-11-30 | 3 of 3 | 3 of 3 |
| f9e8c073 | knowledge-update | s20:5 | 2023-05-11 | 2023-06-28 | 2023-11-07 | 3 of 3 | 3 of 3 |

- **Knowledge-update (9 questions):** the message that faded is always the older value, which a
  newer one has replaced. Forgetting it is what decay is for, and 7 of the 9 were still answered
  right every time. The other two, `031748ae` and `c4ea545c`, ask about the old value as well as
  the new one, and went from 3 of 3 to 0 of 3. So the count overstates the harm here.
- **Temporal-reasoning (3 questions):** here the forgetting is a real loss. `gpt4_4ef30696` lost
  both of its messages and went from 3 of 3 to 0 of 3.

## Reinforcement

Difference from plain:

| Kind | Questions | plain | reinforce | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.722 | **-0.111** | -0.222 to +0.000 | 0 | 2 | 4 |
| single-session-assistant | 11 | 0.727 | 0.758 | **+0.030** | +0.000 to +0.091 | 1 | 0 | 10 |
| multi-session | 26 | 0.615 | 0.564 | **-0.051** | -0.167 to +0.064 | 2 | 5 | 19 |
| temporal-reasoning | 27 | 0.741 | 0.778 | **+0.037** | -0.049 to +0.123 | 3 | 1 | 23 |
| knowledge-update | 16 | 0.896 | 0.875 | **-0.021** | -0.062 to +0.000 | 0 | 1 | 15 |
| **Overall** | 100 | 0.773 | 0.763 | **-0.010** | -0.050 to +0.030 | 6 | 9 | 85 |

No question got exactly plain's notes: 98 got other notes, and 2 the same notes in another order. On average 5.8 of the 30 notes were replaced. (Two runs of plain differ too, but far
less: see the last section.)

### Touches and strength added

|  | Touches | Per question | Strength added | Per question | Share of strength |
| --- | ---: | ---: | ---: | ---: | ---: |
| By search | 119,719 | 1,197.2 | 6,815.7 | 68.2 | 0.990 |
| By repeat | 166 | 1.7 | 71.3 | 0.7 | 0.010 |

Almost all the strength comes from searches. Repeats are rare: in 100 memories, a new fact was
similar enough to an older note (0.85) only 166 times.

### How similar the search touches were

| Similarity | Touches | Share |
| --- | ---: | ---: |
| -0.1 to 0.0 | 17 | 0.000 |
| 0.0 to 0.1 | 1,781 | 0.015 |
| 0.1 to 0.2 | 29,304 | 0.245 |
| 0.2 to 0.3 | 56,843 | 0.475 |
| 0.3 to 0.4 | 24,083 | 0.201 |
| 0.4 to 0.5 | 6,250 | 0.052 |
| 0.5 to 0.6 | 1,243 | 0.010 |
| 0.6 to 0.7 | 179 | 0.001 |
| 0.7 to 0.8 | 17 | 0.000 |
| 0.8 to 0.9 | 2 | 0.000 |

The median is 0.25, and 74% of the touches are below 0.3. Requiring at least 0.3 would keep 27% of
them, and at least 0.4 would keep 6%.

### The same notes keep winning

A touched note scores higher, so the next message is more likely to find it again.

- 43% of the search touches hit a note already at the cap of 2.0, so they added nothing. That is
  why 119,719 touches of 0.1 added 6,816 strength instead of about 12,000.
- 52% of them went to notes from a memory's first five chats. If each message had touched earlier
  notes at random, it would be 34%.
- 5% of the notes end at the cap. They are 22% of the notes returned for the questions, against 8%
  in plain.

## The plain check

Plain's 30 notes were compared with those in `plain-reader2.jsonl`, by text and in order.

| Result | Questions |
| --- | ---: |
| Exactly the same | 70 |
| The same notes, in a slightly different order | 25 |
| One note replaced, at rank 29 or 30 | 5 |

The cause is the embeddings: OpenAI returns slightly different vectors each time for the same text.
A note's similarity moved by 0.00004 in the median and by 0.003 at most. The new code is not the
cause: the old and new rankings gave identical results in 1,000 searches of the same stored
vectors. The reader gets its notes sorted by date, so its prompt was unchanged for 89 of the 100
questions.

## Cost

About $0.36 for all three runs. No chat was extracted again.

| Part | Calls | Cost |
| --- | ---: | ---: |
| Embedding the notes (`embed`) | 14,093 | $0.165 |
| Embedding the user messages (`reinforce`) | 4,720 | $0.026 |
| Embedding the questions (`search`) | 301 | $0.000 |
| **Memory service, from `npm run usage`** | **19,114** | **$0.191** |
| Reader, from the token counts in the results files | 900 | $0.150 |
| Judge, estimated from the length of its prompts | 900 | $0.017 |

## Task 2.6: a minimum similarity, and the split of "wrongly forgotten"

### Reinforcement with a minimum similarity of 0.3

A message can now only touch notes whose similarity to it is at least 0.3. The numbers are in
`reinforce/`, and those of the first run in `reinforce-no-minimum/`.

| | No minimum | Minimum 0.3 |
| --- | ---: | ---: |
| **Accuracy** | **0.763** | **0.730** |
| Each read | 0.760, 0.780, 0.750 | 0.720, 0.760, 0.710 |
| Difference from plain (0.773) | -0.010 | -0.043 |
| 95% range of the difference | -0.050 to +0.030 | -0.087 to -0.003 |
| Questions up / down | 6 / 9 | 4 / 12 |
| Touches by search | 119,719 | 41,221 |
| Touches by repeat | 166 | 166 |
| Strength added by search | 6,816 | 3,961 |
| Strength added by repeat | 71 | 78 |
| Search touches that hit a note at the cap | 43.1% | 3.9% |
| Returned notes that are at the cap | 21.5% | 6.4% |
| Evidence messages with a note returned | 164 of 167 | 164 of 167 |

| Kind | Questions | plain | No minimum | Minimum 0.3 |
| --- | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | 0.833 | 0.722 | 0.667 |
| single-session-assistant | 11 | 0.727 | 0.758 | 0.727 |
| multi-session | 26 | 0.615 | 0.564 | 0.538 |
| temporal-reasoning | 27 | 0.741 | 0.778 | 0.716 |
| knowledge-update | 16 | 0.896 | 0.875 | 0.854 |
| **Overall** | 100 | 0.773 | 0.763 | 0.730 |

How similar the search touches were:

| Similarity | No minimum | Minimum 0.3 |
| --- | ---: | ---: |
| -0.1 to 0.0 | 17 (0.0%) | 0 (0.0%) |
| 0.0 to 0.1 | 1,781 (1.5%) | 0 (0.0%) |
| 0.1 to 0.2 | 29,304 (24.5%) | 0 (0.0%) |
| 0.2 to 0.3 | 56,843 (47.5%) | 0 (0.0%) |
| 0.3 to 0.4 | 24,083 (20.1%) | 32,846 (79.7%) |
| 0.4 to 0.5 | 6,250 (5.2%) | 6,879 (16.7%) |
| 0.5 to 0.6 | 1,243 (1.0%) | 1,290 (3.1%) |
| 0.6 to 0.7 | 179 (0.1%) | 187 (0.5%) |
| 0.7 to 0.8 | 17 (0.0%) | 17 (0.0%) |
| 0.8 to 0.9 | 2 (0.0%) | 2 (0.0%) |

- **The minimum did what it was meant to.** Two thirds of the touches are gone, and the same few
  notes no longer win every time.
- **Accuracy did not improve.** The range against plain now just excludes zero, so by our rule
  reinforcement is measurably worse than plain. The two reinforce runs cannot be told apart: with the
  minimum the score is 0.033 lower, with a range of -0.070 to +0.003.
- **Lost evidence is not the cause.** Both runs return the same number of evidence messages. Some of
  the falls come from the reader: `85fa3a3f` got exactly plain's 30 notes, in another order, and went
  from 3 of 3 to 0 of 3 by adding up four prices wrongly.

### Decay's forgotten evidence, split

On knowledge-update questions, the evidence chats before the latest one hold an old value, which
decay is meant to forget. They are now counted apart. Of the 12 questions counted before, 3 are
wrongly forgotten and 9 are old values.

| What was forgotten | Questions | Evidence messages | plain | decay | Difference | 95% range | Up | Down |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence wrongly forgotten | 3 of 94 | 7 of 153 | 0.556 | 0.000 | -0.556 | -1.000 to +0.000 | 0 | 2 |
| Old value forgotten | 9 of 15 | 9 of 14 | 1.000 | 0.778 | -0.222 | -0.556 to +0.000 | 0 | 2 |
| Notes forgotten, but no evidence | 6 | | 0.722 | 0.667 | -0.056 | -0.167 to +0.000 | 0 | 1 |
| Every note still active | 82 | | 0.760 | 0.707 | -0.053 | -0.110 to +0.000 | 5 | 13 |

The three wrongly forgotten questions are all temporal-reasoning: `370a8ff4`, `b46e15ed` and
`gpt4_4ef30696`.
