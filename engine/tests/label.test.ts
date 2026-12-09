// The call that labels how new notes relate to older ones (spec section 8.3, step 2).
import { describe, expect, test } from "vitest";
import { labelNotes } from "../src/consolidate/label.ts";
import type { Effort } from "../src/consolidate/request.ts";
import { usage } from "../src/db/schema.ts";
import { createModels } from "../src/models/client.ts";
import { fakeModel } from "../src/models/fake.ts";
import type { NoteWithCandidates } from "../src/rules/candidates.ts";
import { connection, quoted, useTestApp } from "./testApp.ts";

useTestApp();

// Every note's text, long enough to quote 4 words from.
const text = (id: number) => `Note ${id} says one thing.`;

// A new note with this id, and candidates with these.
const note = (id: number, ...candidates: number[]): NoteWithCandidates => ({
  id,
  text: text(id),
  candidates: candidates.map((id) => ({ id, text: text(id), similarity: 0.7 })),
});

// In the call, notes 11, 12, 13, 100 and 200 are numbered 1 to 5. The new notes are 4, with
// candidates 1, 2 and 3, and 5, with candidates 2 and 4.
const NOTES = [note(100, 11, 12, 13), note(200, 12, 100)];

let problems: string[] = [];
const label = (notes = NOTES, effort: Effort = "none") => {
  problems = [];
  const onBadAnswer = (problem: string) => problems.push(problem);
  const options = { effort, userId: "q_a__consolidate", onBadAnswer };
  return labelNotes(createModels({ db: connection.db }), notes, options);
};

// Sets the next answer. A pair without quotes quotes the whole text of each of its notes.
const answer = (...relations: object[]) => fakeModel.addReply(quoted({ relations }));

const listed = (newNumber: number, candidate: number, relation = "SAME", reason = "why") => ({
  new: newNumber,
  candidate,
  relation,
  reason,
});

// A pair the quote check let through, as labelNotes returns it.
const kept = (newNote: number, candidate: number, relation: string, reason: string) => ({
  newNote,
  candidate,
  relation,
  reason,
  quotes: { new: text(newNote), candidate: text(candidate) },
  dropped: null,
});

const userMessages = () =>
  fakeModel.sent.map((sent) => {
    if (!("chat" in sent)) throw new Error("Expected only chat calls.");
    return sent.chat.messages[1]!.content as string;
  });

describe("a good answer", () => {
  test("is read as note ids", async () => {
    answer(
      listed(4, 3, "SAME", "Both say it."),
      listed(5, 2, "UPDATES", "It moved."),
      listed(5, 4, "REMOVES", "It ended."),
    );
    expect(await label()).toEqual([
      kept(100, 13, "SAME", "Both say it."),
      kept(200, 12, "UPDATES", "It moved."),
      kept(200, 100, "REMOVES", "It ended."),
    ]);
    expect(fakeModel.sent).toHaveLength(1);
  });

  test("may list nothing", async () => {
    answer();
    expect(await label()).toEqual([]);
  });

  test("may give several relations to one new note, and one candidate to several", async () => {
    answer(listed(4, 1), listed(4, 2), listed(5, 2));
    expect(await label()).toMatchObject([
      { newNote: 100, candidate: 11 },
      { newNote: 100, candidate: 12 },
      { newNote: 200, candidate: 12 },
    ]);
  });
});

describe("the call", () => {
  test.each(["none", "low"] as const)("is sent at effort %s", async (effort) => {
    fakeModel.addReply('{"relations": []}', { input: 900, output: 20 });
    await label(NOTES, effort);

    expect(fakeModel.sent).toMatchObject([
      {
        chat: {
          model: "gpt-6-luna",
          reasoning_effort: effort,
          max_completion_tokens: 4000,
          prompt_cache_options: { mode: "explicit" }, // caching off
          response_format: { type: "json_schema", json_schema: { strict: true } },
          messages: [{ role: "system" }, { role: "user" }],
        },
      },
    ]);
    expect(await connection.db.select().from(usage)).toMatchObject([
      { userId: "q_a__consolidate", phase: "consolidate", inputTokens: 900, outputTokens: 20 },
    ]);
  });

  test("gives every note one number, in the order they were saved, then lists the pairs", async () => {
    answer();
    await label();
    // Notes 12 and 100 are each sent once, though they appear in two pairs.
    expect(userMessages()).toEqual([
      `<notes>
<note number="1">Note 11 says one thing.</note>
<note number="2">Note 12 says one thing.</note>
<note number="3">Note 13 says one thing.</note>
<note number="4">Note 100 says one thing.</note>
<note number="5">Note 200 says one thing.</note>
</notes>

<new_notes>
<new_note number="4" candidates="1, 2, 3"/>
<new_note number="5" candidates="2, 4"/>
</new_notes>`,
    ]);
  });
});

describe("a bad answer", () => {
  const good = { relations: [listed(4, 1)] };
  const notNew = "is not a new note";
  const notItsOwn = "is not one of note";
  const bad: [name: string, answer: unknown, why: string][] = [
    ["a note matched with itself", { relations: [listed(4, 4)] }, "pairs note 4 with itself"],
    ["a pair the wrong way round", { relations: [listed(4, 5)] }, notItsOwn],
    ["a pair the wrong way round, from a candidate", { relations: [listed(1, 4)] }, notNew],
    ["a candidate that is no new note's", { relations: [listed(2, 1)] }, notNew],
    ["another new note's candidate", { relations: [listed(5, 1)] }, notItsOwn],
    ["note 6, which was not sent", { relations: [listed(6, 1)] }, notNew],
    ["note 0", { relations: [listed(0, 1)] }, notNew],
    ["candidate 6", { relations: [listed(4, 6)] }, notItsOwn],
    ["candidate 0", { relations: [listed(4, 0)] }, notItsOwn],
    ["a good pair and an unknown one", { relations: [listed(4, 1), listed(9, 1)] }, notNew],
    ["a pair twice", { relations: [listed(4, 1), listed(5, 2), listed(4, 1)] }, "twice"],
    ["a pair twice, with other relations",
      { relations: [listed(4, 1), listed(4, 1, "UPDATES")] }, "twice"],
    ["an unknown relation", { relations: [listed(4, 1, "REPLACES")] }, "wrong shape"],
    ["UNRELATED", { relations: [listed(4, 1, "UNRELATED")] }, "wrong shape"],
    ["a note number as text", { relations: [{ ...listed(4, 1), new: "4" }] }, "wrong shape"],
    ["half a note", { relations: [listed(4.5, 1)] }, "wrong shape"],
    ["no reason", { relations: [{ new: 4, candidate: 1, relation: "SAME" }] }, "wrong shape"],
    ["no quotes", { relations: [{ ...listed(4, 1), new_quote: "Note 100 says one" }] },
      "wrong shape"],
    ["another field", { relations: [{ ...listed(4, 1), sure: true }] }, "wrong shape"],
    ["a list", [listed(4, 1)], "wrong shape"],
    ["nothing", {}, "wrong shape"],
  ];
  const replies: [name: string, set: () => void, why: string][] = [
    ...bad.map(([name, value, why]): (typeof replies)[number] => [
      name,
      () => fakeModel.addReply(quoted(value)),
      why,
    ]),
    ["broken JSON", () => fakeModel.addReply('{"relations": ['), "not JSON"],
    ["no text", () => fakeModel.addReply(""), "not JSON"],
    [
      "a good answer that was cut off",
      () => fakeModel.addReply(quoted(good), {}, "length"),
      'stopped with "length"',
    ],
  ];

  test.each(replies)("with %s is refused and asked again", async (_, set, why) => {
    set();
    answer(listed(5, 4, "UPDATES"));
    expect(await label()).toEqual([kept(200, 100, "UPDATES", "why")]);
    const [first, second] = fakeModel.sent;
    expect(fakeModel.sent).toHaveLength(2);
    expect(second).toEqual(first);
    expect(problems).toEqual([expect.stringContaining(why)]);
  });

  test.each(replies)("with %s, three times in a row, is an error", async (_, set, why) => {
    for (let i = 0; i < 3; i++) set();
    answer(); // never asked for
    await expect(label()).rejects.toThrow(why);
    expect(fakeModel.sent).toHaveLength(3);
    // Every call was paid for, so every call is in the usage table.
    expect(await connection.db.$count(usage)).toBe(3);
  });

  test("twice, and then a good one, is fine", async () => {
    for (const set of [replies[0]![1], replies[1]![1]]) set();
    answer(listed(4, 1));
    expect(await label()).toHaveLength(1);
    expect(problems).toHaveLength(2);
  });

  test("is counted for each call on its own", async () => {
    // Two calls. In each, note 1 is candidate 1, and the new notes are 2 to 9.
    const notes = Array.from({ length: 16 }, (_, i) => note(100 + i, 1));
    for (let i = 0; i < 2; i++) {
      fakeModel.addReply("bad");
      fakeModel.addReply("bad");
      answer(listed(2, 1));
    }
    expect(await label(notes)).toMatchObject([{ newNote: 100 }, { newNote: 108 }]);
    expect(fakeModel.sent).toHaveLength(6);
  });
});

describe("the quote check", () => {
  // Quotes are given by note id: the whole text, or the words from `from` to `to`.
  const quote = (id: number, from = 0, to?: number) =>
    text(id).split(" ").slice(from, to).join(" ");
  const withQuotes = (pair: object, newQuote: string, candidateQuote: string) => ({
    ...pair,
    new_quote: newQuote,
    candidate_quote: candidateQuote,
  });

  test("keeps a pair whose quotes come from its own notes", async () => {
    answer(withQuotes(listed(4, 1), quote(100, 0, 4), quote(11, 1)));
    expect(await label()).toEqual([
      { ...kept(100, 11, "SAME", "why"), quotes: { new: "Note 100 says one", candidate: "11 says one thing." } },
    ]);
  });

  test.each([
    ["a new note's quote from its candidate", withQuotes(listed(4, 1), quote(11), quote(11)),
      "the new note's quote is not in note 100"],
    ["a new note's quote from another new note", withQuotes(listed(4, 1), quote(200), quote(11)),
      "the new note's quote is not in note 100"],
    ["a candidate's quote from the new note", withQuotes(listed(4, 1), quote(100), quote(100)),
      "the candidate's quote is not in note 11"],
    ["a candidate's quote from another candidate", withQuotes(listed(4, 1), quote(100), quote(12)),
      "the candidate's quote is not in note 11"],
    ["a quote of 3 words", withQuotes(listed(4, 1), quote(100, 2), quote(11)),
      "the new note's quote has fewer than 4 words"],
    ["a quote of words in no note", withQuotes(listed(4, 1), "Note 100 says two things.", quote(11)),
      "the new note's quote is not in note 100"],
  ])("drops a pair with valid numbers but %s, and does not ask again", async (_, pair, why) => {
    answer(pair);
    expect(await label()).toEqual([
      { newNote: 100, candidate: 11, relation: "SAME", reason: "why", quotes: expect.anything(), dropped: why },
    ]);
    expect(fakeModel.sent).toHaveLength(1);
    expect(problems).toEqual([]);
  });

  test("drops a pair whose quote is in two notes of the call", async () => {
    // "says one thing." is in every note; "one thing. note" in none.
    const notes = [note(100, 11), { ...note(200, 12), text: "Note 100 says one thing, twice." }];
    answer(withQuotes(listed(3, 1), quote(100, 0, 4), quote(11)));
    expect(await label(notes)).toMatchObject([
      { newNote: 100, candidate: 11, dropped: "the new note's quote is also in note 200" },
    ]);
  });

  test("keeps the rest of an answer when one pair is dropped", async () => {
    answer(
      listed(4, 1, "SAME"),
      withQuotes(listed(4, 2, "UPDATES"), quote(11), quote(12)),
      listed(5, 4, "REMOVES"),
    );
    expect(await label()).toEqual([
      kept(100, 11, "SAME", "why"),
      expect.objectContaining({ candidate: 12, dropped: "the new note's quote is not in note 100" }),
      kept(200, 100, "REMOVES", "why"),
    ]);
  });

  test("matches after evening out quotation marks, dashes, spaces and letter case", async () => {
    // In the call: 1 is note 11, 2 is note 100 and 3 is note 200.
    const notes = [
      { ...note(100, 11), text: `On 2023-05-28 the user said "Max's" bowl is 2-3 cups.` },
      { ...note(200, 11), text: "On 2023-05-28 the user said it rained." },
    ];
    answer(withQuotes(listed(2, 1), "SAID “MAX’S”  BOWL is 2–3 cups.", quote(11)));
    expect(await label(notes)).toMatchObject([{ newNote: 100, candidate: 11, dropped: null }]);
  });

  test("needs whole words: a quote that starts inside a word is not in the note", async () => {
    // "ote 100 says one" is inside "Note 100 says one", but "ote" is not a word of it.
    answer(withQuotes(listed(4, 1), "ote 100 says one", quote(11)));
    expect(await label()).toMatchObject([
      { dropped: "the new note's quote is not in note 100" },
    ]);
  });

  test("runs only on an answer that passed the other checks", async () => {
    // A bad quote in an answer with a bad pair: the answer is asked for again.
    fakeModel.addReply(quoted({ relations: [withQuotes(listed(4, 1), "x", "y"), listed(4, 4)] }));
    answer();
    expect(await label()).toEqual([]);
    expect(problems).toEqual([expect.stringContaining("pairs note 4 with itself")]);
  });
});

test("a call that fails is not asked again", async () => {
  // No reply is set, so the fake model fails.
  await expect(label()).rejects.toThrow("no reply is set");
  expect(fakeModel.sent).toHaveLength(1);
});

describe("the number of calls", () => {
  // The ids of the new notes of each call.
  const sentNew = () =>
    userMessages().map((text) => {
      const ids = [...text.matchAll(/<note number="(\d+)">Note (\d+) says/g)];
      const idOf = new Map(ids.map(([, number, id]) => [number, Number(id)]));
      return [...text.matchAll(/<new_note number="(\d+)"/g)].map(([, number]) => idOf.get(number));
    });

  test("20 new notes make 3 calls, of at most 8", async () => {
    for (let call = 0; call < 3; call++) answer(listed(2, 1));
    const notes = Array.from({ length: 20 }, (_, i) => note(101 + i, 1));
    // The first note of each call.
    expect(await label(notes)).toMatchObject([
      { newNote: 101 },
      { newNote: 109 },
      { newNote: 117 },
    ]);
    expect(sentNew()).toEqual([
      [101, 102, 103, 104, 105, 106, 107, 108],
      [109, 110, 111, 112, 113, 114, 115, 116],
      [117, 118, 119, 120],
    ]);
  });

  test("a call holds at most 40 pairs: notes with 10 candidates each go 4 to a call", async () => {
    const candidates = Array.from({ length: 10 }, (_, i) => i + 1);
    const notes = Array.from({ length: 9 }, (_, i) => note(101 + i, ...candidates));
    for (let call = 0; call < 3; call++) answer();
    await label(notes);
    expect(sentNew()).toEqual([
      [101, 102, 103, 104],
      [105, 106, 107, 108],
      [109],
    ]);
  });

  test("a note that would pass 40 pairs starts the next call", async () => {
    // 9 + 9 + 9 + 9 = 36 pairs, so the fifth note, with 5 more, goes to the next call; then
    // 5 + 1 + 1 + 1 + 1 pairs, and the eighth note of that call ends it.
    const nine = Array.from({ length: 9 }, (_, i) => i + 1);
    const notes = [
      ...Array.from({ length: 4 }, (_, i) => note(101 + i, ...nine)),
      note(105, 1, 2, 3, 4, 5),
      ...Array.from({ length: 8 }, (_, i) => note(106 + i, 1)),
    ];
    for (let call = 0; call < 3; call++) answer();
    await label(notes);
    expect(sentNew()).toEqual([
      [101, 102, 103, 104],
      [105, 106, 107, 108, 109, 110, 111, 112],
      [113],
    ]);
  });

  test("a note with no candidates makes no call", async () => {
    expect(await label([note(1)])).toEqual([]);
    expect(await label([])).toEqual([]);
    expect(fakeModel.sent).toEqual([]);
  });

  test("notes with no candidates are not sent along with the others", async () => {
    // Notes 0, 2, …, 10 are numbered 1 to 6, and note 50 is 7.
    answer(listed(2, 7));
    const notes = Array.from({ length: 12 }, (_, i) => note(i, ...(i % 2 === 0 ? [50] : [])));
    expect(await label(notes)).toMatchObject([{ newNote: 2, candidate: 50 }]);
    expect(sentNew()).toEqual([[0, 2, 4, 6, 8, 10]]);
  });
});
