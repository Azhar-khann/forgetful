# Why decisions 2, 3, 4 and 9 named the wrong new note (task 3.6)

In the hand check of the first consolidate run (`consolidate/decisions.md`, 9 December 2026), the
reasons of four applied `SAME` labels describe a different note than the new note the label hid.
This file says which numbers the notes had in the call that made each label, and who got the
number wrong.

**Finding: the model wrote the wrong number, and our code read it correctly.** In all four, the
pair's numbers name the new note the label hid and one of that note's own candidates, while the
reason describes only the older note, as if the model had compared that note with itself. In
three of the four calls, no other new note matches the reason; in the fourth (decision 3), one
other new note could. Sending the rebuilt calls again showed the same mistake in the model's own
answers. No code was changed for it: the quote check (spec section 8.3, step 2) is what catches
it.

## How the calls were rebuilt

`cd engine && npm run call:rebuild -- <memory> <new note> [--send N]` rebuilds the call that
labelled one new note, from the memory in the database:

1. The notes that a pass on that day or later hid are made active again, inside a transaction that
   is always rolled back, so the database is left as it was. A note hidden by an earlier day's pass
   stays hidden, as it was when the call was made.
2. The day's notes, their candidates, the calls and the request are then made by the same code
   that made them in the run: `findCandidates`, `inBatches` and `buildRequest`. The numbers come
   from `numberNotes`, the function that `parseRelations` also uses to turn the model's numbers
   back into notes.
3. As a check, every label that the day's notes kept must name one of the rebuilt candidates, with
   the same similarity. It held for every note of all four days. The labelling instructions and
   request code had not changed since the run.

The model's answers themselves were not kept. With `--send 3`, each rebuilt request was sent
three more times, to see the numbers the model writes. The third call for decisions 2 and 3 was
lost to OpenAI server errors. The 10 that were answered cost $0.004 and are logged in `usage`
with phase `consolidate` and no memory.

## Decision 2: question `1a1907b4`, 2023-05-26, call 5 of 6

| Number | Note | |
| ---: | --- | --- |
| 1 | 394894 | "On 2023-05-21 the user said they got their new binoculars exactly three weeks earlier, on 2023-04-30, after waiting for months." |
| 4 | 398221, new | "On 2023-05-26 the user said they got the last bag of dog food about two weeks ago (around 2023-05-12) and should get another soon." |

- `<new_note number="4" candidates="1"/>`: note 1 is note 4's only candidate.
- The label: `SAME` 4 with 1, "Both notes give the same binoculars purchase date and say the user
  had waited for months."
- The reason describes note 1 only. The call's other new notes (5, 7 to 12) are about pet supplies;
  none mentions binoculars, and none has note 1 as a candidate.
- Sent again: twice, the model listed no pair.

## Decision 3: question `3a704032`, 2023-05-24, call 2 of 8

| Number | Note | |
| ---: | --- | --- |
| 22 | 404189 | "On 2023-05-24 the user said they had been really into literary fiction lately." |
| 23 | 404195, new | "On 2023-05-24 the user said they were interested in Goodreads and The Rumpus Book Club as communities for discussing literary fiction." |
| 24 | 404196, new | "On 2023-05-24 the assistant said The Rumpus Book Club typically announces its monthly book selection on the 1st of each month, with author participation often included in discussions." |
| 25 | 404197, new | "On 2023-05-24 the assistant recommended Goodreads, Book of the Month Club, The Rumpus Book Club, Literary Hub, …" |

- `<new_note number="24" candidates="23"/>` and `<new_note number="25" candidates="23, 24"/>`.
- The label: `SAME` 24 with 23, "Both identify Goodreads and The Rumpus Book Club as
  literary-fiction discussion communities." Note 23 also got `UPDATES` with 22.
- The reason describes note 23. Note 24 names only The Rumpus Book Club. Note 25, the next number,
  names both communities and has note 23 as a candidate, so the model may have meant 25.
- Sent again, one answer listed `UPDATES` 23 with 22 and `UPDATES` 24 with 23, the second with the
  reason "The newer note specifies another current interest, Goodreads and The Rumpus Book Club,
  replacing the earlier general interest in literary fiction". That reason describes note 23 as the
  new note and note 22 as the older one: both numbers are one too high. The other answer listed two
  other pairs.

## Decision 4: question `577d4d32`, 2023-05-28, call 2 of 8

| Number | Note | |
| ---: | --- | --- |
| 10 | 414292 | "On 2023-05-28 the user said they were working on thesis research about the impact of AI on job markets." |
| 11 | 414294 | "On 2023-05-28 the user said they submitted their thesis proposal last Friday (2023-05-26) and felt relieved." |
| 12 | 414305, new | "On 2023-05-28 the user said they met with their thesis advisor, Dr. Smith, three times to discuss research design and methodology before submitting the proposal." |
| 13 | 414306, new | "On 2023-05-28 the user said their last meeting with Dr. Smith was on February 17th and Dr. Smith suggested changes to the sampling strategy that the user incorporated into the final draft." |
| 14 | 414307, new | "On 2023-05-28 the user said the meetings with Dr. Smith clarified their research design and left them more confident about their methodology, but they were still unsure about their data analysis plan." |
| 15 | 414308, new | "On 2023-05-28 the user was considering statistical software such as R or Python for their thesis study." |
| 16 | 414309, new | "On 2023-05-28 the assistant said R is particularly strong for traditional statistical modeling, …" |

- `<new_note number="12" candidates="11"/>`, `<new_note number="13" candidates="12, 2"/>`,
  `<new_note number="14" candidates="13, 12, 2"/>`.
- The call's labels form a chain, and each reason describes only the candidate:
  - `SAME` 12 with 11, applied: "Both say the user submitted the thesis proposal on May 26 and felt
    relieved." This hid note 12, "met with Dr. Smith three times", which is not in the sample, so
    the run lost that fact too.
  - `SAME` 13 with 12, skipped because note 12 was already merged: "Both say the user met Dr. Smith
    three times …"
  - `SAME` 14 with 13, applied (decision 4): "Both say the last meeting was February 17 and the user
    incorporated Dr. Smith's sampling-strategy changes."
- No other new note says what the reason says.
- Sent again, one answer listed `SAME` 15 with 10, "Both say the user is researching AI's impact on
  job markets", and `SAME` 16 with 15, "Both say the user is considering R or Python for the thesis
  study": the same mistake on two other pairs, each reason describing only the candidate. The other
  two answers listed one `UPDATES` (19 with 15) or nothing.

## Decision 9: question `c6853660`, 2023-05-02, call 2 of 2

| Number | Note | |
| ---: | --- | --- |
| 6 | 432288 | "On 2023-05-02 the user said they were preparing for their asylum interview." |
| 10 | 432292, new | "On 2023-05-02 the user said they expected to need to find a job after their asylum application was approved and wanted to learn about the US job market and interview process." |

- `<new_note number="10" candidates="6, 7"/>`.
- The label: `SAME` 10 with 6, "Both say the user was preparing for their asylum interview."
- The reason describes note 6 only. No other new note of the call (8 to 14) says the user was
  preparing for the interview.
- Sent again: three times, the model listed no pair.

## What this means

- The cause is the model, not our numbering: the rebuilt numbers turn into exactly the notes the
  labels name, and the model's own answers, sent again, show pairs whose reason describes other
  notes than its numbers name.
- The mistake is not the old one of two copies of a note (fixed on 9 December 2026), since every
  note now has one number. The model still describes one note as both notes of a pair, and then
  writes the number of a new note whose candidate it is, or a number one off.
- It is not rare in these calls: besides the four sampled labels, decision 4's call made the same
  mistake on two more pairs, one of them applied.
- None of the four questions needed a note these labels hid, and their scores did not drop
  (`3a704032` went from 1 to 3 of 3 right; the others stayed at 3).
- The quote check catches this: a quote copied from the older note is not in the new note, so the
  pair is dropped and counted, and both notes stay.
