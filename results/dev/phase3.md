# Phase 3: consolidation on the development set

Run on 9 December 2026 on the 100 development questions, with consolidation at reasoning effort
low (chosen by the hand check in task 3.2). Every answer was read three times from the same notes
and judged by `gpt-6-luna`. A question's score is the share of its three reads judged right.

- `consolidate` (consolidation alone, `w` 0): **0.807** against plain's 0.773, a difference of
  +0.033 with a 95% range of -0.003 to +0.073. No measurable difference.
- `all` (decay, reinforcement with its minimum similarity, consolidation, `w` 0.5): **0.730**, a
  difference of -0.043 with a range of -0.100 to +0.013. No measurable difference.

Each version's full numbers are in its folder, now `first-consolidation/consolidate/` and
`first-consolidation/all/` (moved there in task 3.7, when both were run again; see "Second run"
below). Two files in `first-consolidation/consolidate/` are for checking by hand: `decisions.md`
(30 applied labels) and `recount.md` (3 knowledge-update questions).

## Accuracy

The average of the three reads, with the versions of phase 2 for comparison:

| Kind | Questions | plain | decay | reinforce | consolidate | all |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | 0.833 | 0.500 | 0.667 | 0.944 | 0.667 |
| single-session-assistant | 11 | 0.727 | 0.727 | 0.727 | 0.727 | 0.727 |
| multi-session | 26 | 0.615 | 0.526 | 0.538 | 0.641 | 0.603 |
| temporal-reasoning | 27 | 0.741 | 0.704 | 0.716 | 0.802 | 0.716 |
| knowledge-update | 16 | 0.896 | 0.708 | 0.854 | 0.917 | 0.750 |
| **Overall** | 100 | 0.773 | 0.690 | 0.730 | 0.807 | 0.730 |

Each read of the two new versions:

| Version | Read 1 | Read 2 | Read 3 | **Average** |
| --- | ---: | ---: | ---: | ---: |
| consolidate | 0.840 | 0.820 | 0.760 | **0.807** |
| all | 0.710 | 0.760 | 0.720 | **0.730** |

## consolidate against plain

| Kind | Questions | plain | consolidate | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.944 | **+0.111** | +0.000 to +0.333 | 1 | 0 | 5 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.641 | **+0.026** | -0.064 to +0.115 | 5 | 3 | 18 |
| temporal-reasoning | 27 | 0.741 | 0.802 | **+0.062** | -0.012 to +0.148 | 4 | 1 | 22 |
| knowledge-update | 16 | 0.896 | 0.917 | **+0.021** | -0.062 to +0.125 | 1 | 1 | 14 |
| **Overall** | 100 | 0.773 | 0.807 | **+0.033** | -0.003 to +0.073 | 11 | 5 | 84 |

## all against plain

| Kind | Questions | plain | all | Difference | 95% range | Up | Down | Same |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 14 |
| single-session-preference | 6 | 0.833 | 0.667 | **-0.167** | -0.389 to +0.000 | 0 | 2 | 4 |
| single-session-assistant | 11 | 0.727 | 0.727 | **+0.000** | +0.000 to +0.000 | 0 | 0 | 11 |
| multi-session | 26 | 0.615 | 0.603 | **-0.013** | -0.128 to +0.103 | 3 | 4 | 19 |
| temporal-reasoning | 27 | 0.741 | 0.716 | **-0.025** | -0.148 to +0.086 | 3 | 4 | 20 |
| knowledge-update | 16 | 0.896 | 0.750 | **-0.146** | -0.354 to +0.042 | 1 | 4 | 11 |
| **Overall** | 100 | 0.773 | 0.730 | **-0.043** | -0.100 to +0.013 | 7 | 14 | 79 |

## What consolidation did

Labels, over the 100 questions:

`consolidate`

| Relation | Received | Applied | Skipped | Why skipped |
| --- | ---: | ---: | ---: | ---: |
| SAME | 154 | 147 | 7 | merged into a more similar note: 4; older note not active: 3 |
| UPDATES | 237 | 232 | 5 | older note not active: 5 |
| REMOVES | 0 | 0 | 0 |  |

`all`

| Relation | Received | Applied | Skipped | Why skipped |
| --- | ---: | ---: | ---: | ---: |
| SAME | 167 | 163 | 4 | older note not active: 4 |
| UPDATES | 212 | 206 | 6 | older note not active: 6 |
| REMOVES | 1 | 1 | 0 |  |

Notes per question when the question is asked, on average, by what hid them.

`consolidate`

| Kind | Questions | Total | Active | Merged | Superseded | Removed | Faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 657.2 | 1.7 | 2.1 | 0.0 | 0.0 |
| single-session-preference | 6 | 665.3 | 660.2 | 2.3 | 2.8 | 0.0 | 0.0 |
| single-session-assistant | 11 | 653.4 | 650.8 | 0.6 | 1.9 | 0.0 | 0.0 |
| multi-session | 26 | 638.2 | 634.5 | 1.3 | 2.4 | 0.0 | 0.0 |
| temporal-reasoning | 27 | 639.7 | 635.8 | 1.6 | 2.4 | 0.0 | 0.0 |
| knowledge-update | 16 | 674.5 | 670.6 | 1.6 | 2.3 | 0.0 | 0.0 |
| **Overall** | 100 | 650.9 | 647.1 | 1.5 | 2.3 | 0.0 | 0.0 |

`all`

| Kind | Questions | Total | Active | Merged | Superseded | Removed | Faded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 661.0 | 656.2 | 2.5 | 2.3 | 0.0 | 0.0 |
| single-session-preference | 6 | 665.3 | 660.8 | 2.3 | 2.2 | 0.0 | 0.0 |
| single-session-assistant | 11 | 653.4 | 650.2 | 1.4 | 1.8 | 0.0 | 0.0 |
| multi-session | 26 | 638.2 | 634.6 | 1.3 | 2.3 | 0.0 | 0.0 |
| temporal-reasoning | 27 | 639.7 | 545.5 | 1.5 | 1.8 | 0.0 | 90.9 |
| knowledge-update | 16 | 674.5 | 494.8 | 1.5 | 2.1 | 0.0 | 176.2 |
| **Overall** | 100 | 650.9 | 594.5 | 1.6 | 2.1 | 0.0 | 52.7 |

The similarity of the two notes of each applied label.

`consolidate`

| Relation | Applied | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME | 147 | 0.646 | 0.857 | 0.981 |
| UPDATES | 232 | 0.681 | 0.806 | 0.899 |
| REMOVES | 0 | nan | nan | nan |

`all`

| Relation | Applied | 10th percentile | Median | 90th percentile |
| --- | ---: | ---: | ---: | ---: |
| SAME | 163 | 0.643 | 0.838 | 0.968 |
| UPDATES | 206 | 0.683 | 0.802 | 0.915 |
| REMOVES | 1 | 0.713 | 0.713 | 0.713 |

## Evidence

| Version | Stale evidence | Old value forgotten | Wrongly forgotten |
| --- | ---: | ---: | ---: |
| plain | 14 of 15 | 0 of 15 | 0 of 94 |
| decay | 5 of 15 | 9 of 15 | 3 of 94 |
| consolidate | 14 of 15 | 0 of 15 | 1 of 94 |
| all | 5 of 15 | 9 of 15 | 4 of 94 |

Stale evidence and old value forgotten are counted on the 15 answerable knowledge-update
questions; wrongly forgotten on all 94 answerable questions.

## What it means

- **Consolidation hides very little.** In `consolidate` it hid 3.8 of 651 notes per question
  (0.6%): 1.5 merged and 2.3 superseded. It never removed a note, and `all` removed one. The
  labelling calls cost $2.14 for about 380 hidden notes. Memory size barely changes, so the
  "same accuracy, smaller memory" outcome of risk 1 (spec section 15) does not happen either.
- **Its accuracy difference is not measurable, and much of it is the reader.** 46 questions got
  exactly plain's 30 notes, and 7 of the 16 questions whose score changed are among them. Their
  reader saw the same prompt as plain's, so those changes are the reader's randomness between
  runs, not consolidation.
- **It replaced an old value in only 1 of the 15 knowledge-update questions:** `f9e8c073`, where
  "attended three sessions" was superseded by "attended five sessions". The tightened test of task
  3.2 leaves the others alone on purpose when the older note holds another fact too, as in
  `031748ae`, where "team of 4" stays beside "team of five" because the older note also holds the
  job title.
- **Stale evidence cannot show even that one replacement.** It counts by message, and
  `f9e8c073`'s older evidence message also produced an unrelated note, about a memorial, which is
  still active and returned. So stale evidence stays at 14 of 15 for `consolidate`.
- **The one wrongly forgotten question of `consolidate` is a counting artifact.** In `37f165cf`,
  "The Nightingale, 440 pages, took 3 weeks" was superseded by "The Nightingale, 440 pages, took
  5 weeks". The page count the question needs is still in an active note, but an UPDATES does not
  carry the hidden note's messages to the new note the way a merge does, so its evidence message
  has no active note left.
- **`all`'s forgetting is decay's.** Its 9 old values forgotten and 3 temporal-reasoning questions
  with lost evidence are exactly decay's. Its fourth wrongly forgotten question is
  `consolidate`'s artifact. Against `decay` alone, `all` is 0.040 higher, with a range of -0.003
  to +0.090.
- **Applied SAME labels have a median similarity of 0.857** (10th percentile 0.646, 90th 0.981)
  in `consolidate`, so about half of them are below the 0.85 that "mentioned again" uses for a
  repeat (spec section 8.2). Some applied SAME labels pair unrelated notes, for example a note
  about dog food merged into one about binoculars (the first run's `decisions.md`, number 2), so these numbers
  should wait for the hand check before task 4.1 uses them.

## Cost

| Part | `consolidate` | `all` |
| --- | ---: | ---: |
| Labelling calls (`consolidate`) | $2.135 | $2.129 |
| Embeddings: notes, questions, and for `all` the user messages | $0.055 | $0.081 |
| Reader, three reads, from the token counts in the results files | $0.051 | $0.050 |
| Judge, estimated from the length of its prompts | $0.006 | $0.006 |
| **Total** | **$2.25** | **$2.27** |

The reader read about 1,450 input tokens per question in both, as in plain. One trial question
of `consolidate` before the run cost another $0.02. No chat was extracted again.

## Second run (task 3.7, 9 December 2026)

Both versions were run again, on the same 100 questions with three reads each, after task 3.6
gave each listed pair a quote from each of its two notes (spec section 8.3, step 2). The first
run's folders are in `first-consolidation/`, with `mixups.md`, which shows that the four mixed-up
labels of the first hand check were the model's wrong numbers. The new folders are `consolidate/`
and `all/`. Two files in `consolidate/` are for checking by hand: `decisions.md` (30 applied
labels, seed 20261210, with their quotes) and `dropped.md` (all 16 pairs the quote check dropped).

### Accuracy

| Kind | Questions | plain | consolidate, first | consolidate, second | all, first | all, second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| single-session-user | 14 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| single-session-preference | 6 | 0.833 | 0.944 | 0.778 | 0.667 | 0.667 |
| single-session-assistant | 11 | 0.727 | 0.727 | 0.727 | 0.727 | 0.727 |
| multi-session | 26 | 0.615 | 0.641 | 0.615 | 0.603 | 0.564 |
| temporal-reasoning | 27 | 0.741 | 0.802 | 0.753 | 0.716 | 0.741 |
| knowledge-update | 16 | 0.896 | 0.917 | 0.917 | 0.750 | 0.771 |
| **Overall** | 100 | 0.773 | 0.807 | 0.777 | 0.730 | 0.730 |

The difference from plain in the second run, with its 95% range (first run in brackets):

| Kind | consolidate | all |
| --- | --- | --- |
| single-session-user | +0.000 (+0.000) | +0.000 (+0.000) |
| single-session-preference | -0.056, -0.222 to +0.111 (+0.111) | -0.167, -0.278 to -0.056 (-0.167) |
| single-session-assistant | +0.000 (+0.000) | +0.000 (+0.000) |
| multi-session | +0.000, -0.077 to +0.077 (+0.026) | -0.051, -0.141 to +0.000 (-0.013) |
| temporal-reasoning | +0.012, -0.074 to +0.086 (+0.062) | +0.000, -0.136 to +0.136 (-0.025) |
| knowledge-update | +0.021, -0.062 to +0.125 (+0.021) | -0.125, -0.333 to +0.062 (-0.146) |
| **Overall** | **+0.003, -0.030 to +0.040** (+0.033) | **-0.043, -0.100 to +0.010** (-0.043) |

Each read: `consolidate` 0.790, 0.770, 0.770; `all` 0.740, 0.720, 0.730. Neither version is
measurably different from plain. `consolidate` fell from 0.807 to 0.777 between the two runs
(-0.030, range -0.063 to +0.000), which supports the first run's reading that much of its +0.033
was the reader: in the second run 51 questions got exactly plain's notes, and 7 of the 17
questions whose score changed are among them. `all`'s preference range is the only one that
excludes zero, on 6 questions, 3 of them down; with so few questions the bootstrap range is not
reliable, and the first run had the same -0.167. Against `decay` alone, `all` is +0.040 (range
-0.007 to +0.090), as in the first run.

### The quote check

| | consolidate | all |
| --- | ---: | ---: |
| Pairs listed | 300 | 319 |
| Dropped | 16 (5.3%) | 13 (4.1%) |
| SAME dropped | 11 of 108 | 7 of 98 |
| UPDATES dropped | 5 of 190 | 6 of 219 |
| REMOVES dropped | 0 of 2 | 0 of 2 |

Far below the quarter that would have meant the model was not quoting reliably. Reading the 16
dropped pairs of `consolidate` (`dropped.md`):

- 5 are the mix-up the check was made for: a SAME label whose reason, and whose quote for the new
  note, come from the older note (numbers 4, 5, 7, 10 and 11).
- 5 quotes were not copied exactly: backticks left out (6, 13), words skipped or left out (12,
  16), and "my" for "their" (9).
- 6 quotes are in two notes of the call: in 4 the new note repeats the older note's words, so a
  quote from the older note is in both (1, 2, 3, 14); one quotes the shared opening "On
  2023-05-26 the user said" (8); one is in a third note (15).

So some dropped labels would have been right, mostly near-duplicates that a SAME or UPDATES would
have tidied. Dropping one leaves the duplicate, as in plain, which is the safe side of the test in
spec section 8.3.

### What consolidation did

| | consolidate, first | consolidate, second | all, first | all, second |
| --- | ---: | ---: | ---: | ---: |
| SAME received / applied / skipped | 154 / 147 / 7 | 108 / 97 / 0 | 167 / 163 / 4 | 98 / 91 / 0 |
| UPDATES received / applied / skipped | 237 / 232 / 5 | 190 / 181 / 4 | 212 / 206 / 6 | 219 / 211 / 2 |
| REMOVES received / applied / skipped | 0 / 0 / 0 | 2 / 2 / 0 | 1 / 1 / 0 | 2 / 2 / 0 |
| Notes per question, total / active | 650.9 / 647.1 | 650.9 / 648.1 | 650.9 / 594.5 | 650.9 / 595.0 |
| Merged / superseded / removed per question | 1.5 / 2.3 / 0 | 1.0 / 1.8 / 0.02 | 1.6 / 2.1 / 0.01 | 0.9 / 2.1 / 0.02 |
| Faded per question | 0 | 0 | 52.7 | 52.8 |
| Applied SAME similarity, 10th / median / 90th | 0.646 / 0.857 / 0.981 | 0.665 / 0.870 / 0.981 | 0.643 / 0.838 / 0.968 | 0.694 / 0.882 / 0.987 |

Received counts the pairs that passed the quote check plus those it dropped. The second run's
`consolidate` hid 2.8 notes per question against 3.8. The model listed fewer pairs (300 against
391), and the labels differ a lot from run to run: of the 379 labels applied in the first
`consolidate` run and the 280 in the second, only 145 pairs were applied in both (143 with the
same relation). None of the four mixed-up labels of `mixups.md` was applied again. Whether asking
for quotes made the model list fewer pairs, or this is the model's randomness, one run of each
cannot tell.

### Evidence

| | consolidate, first | consolidate, second | all, first | all, second |
| --- | ---: | ---: | ---: | ---: |
| Stale evidence (plain 14 of 15) | 14 | 14 | 5 | 5 |
| Old value replaced, of 15 | 1 (`f9e8c073`) | 1 (`f9e8c073`) | 0 | 1 (`06db6396`) |
| Old value forgotten, of 15 | 0 | 0 | 9 | 9 |
| Wrongly forgotten, of 94 | 1 | 1 | 4 | 3 |
| of which no note left | 0 | 0 | 3 | 3 |
| of which replaced by an update | 1 (`37f165cf`) | 1 (`37f165cf`) | 1 (`37f165cf`) | 0 |

The first run's old value replaced and split were counted from its notes, dumped after that run,
since its stats had no list of hidden notes.

- **Each run replaced a different real update between two chats.** `consolidate` replaced
  `f9e8c073`'s "three sessions" with "five sessions" again, and left `06db6396`'s painting count
  alone. `all` did the opposite: "had completed four projects" was superseded by "had just
  finished their 5th project", the update the first run missed, while `f9e8c073` kept both values.
  Which real updates get labelled changes from run to run.
- **Stale evidence still cannot see the replacement in `consolidate`:** in `f9e8c073` a note
  about a memorial from the same older message is still returned. In `all`, `06db6396` is not
  stale either way, because decay already stops its old value from being returned, as in `decay`
  alone.
- **The one replaced-by-an-update message of `consolidate` is the same artifact as before:**
  `37f165cf`'s "440 pages, 3 weeks" superseded by "440 pages, 5 weeks", so the page count is
  still in an active note. In the second `all` run, that message kept an active note.
- **`all`'s forgetting is exactly decay's:** the same 3 temporal-reasoning questions with no note
  left and the same 9 old values.

### Cost

| Part | consolidate | all |
| --- | ---: | ---: |
| Labelling calls (`consolidate`), 6,816 and 6,810 | $2.206 | $2.202 |
| Embeddings: notes, questions, and for `all` the user messages | $0.055 | $0.081 |
| Reader, three reads, from the token counts in the results files | $0.051 | $0.051 |
| Judge, estimated as before | $0.006 | $0.006 |
| **Total** | **$2.32** | **$2.34** |

The reader read about 1,450 input tokens per question in both. With the quotes, the longest
labelling answer was 1,443 output tokens in `consolidate` and 1,669 in `all`, reasoning included,
well within the 4,000 limit. The first run made 6,707 labelling calls, the trial question
included, so the cap of 40 pairs per call changed few calls. Rebuilding and sending again the four
mixed-up calls in task 3.6 cost another $0.004.
