// The call that labels how new notes relate to older ones (spec section 8.3, step 2).
import { describe, expect, test } from "vitest";
import { labelNotes } from "../src/consolidate/label.ts";
import type { Effort } from "../src/consolidate/request.ts";
import { usage } from "../src/db/schema.ts";
import { createModels } from "../src/models/client.ts";
import { fakeModel } from "../src/models/fake.ts";
import type { NoteWithCandidates } from "../src/rules/candidates.ts";
import { connection, useTestApp } from "./testApp.ts";

useTestApp();

// A new note with this id, and candidates with these.
const note = (id: number, ...candidates: number[]): NoteWithCandidates => ({
  id,
  text: `Note ${id}.`,
  candidates: candidates.map((id) => ({ id, text: `Note ${id}.`, similarity: 0.7 })),
});

// New notes 1 and 2 of the call. Only the first has a candidate 3.
const NOTES = [note(100, 11, 12, 13), note(200, 12, 100)];

const label = (notes = NOTES, effort: Effort = "none") =>
  labelNotes(createModels({ db: connection.db }), notes, { effort, userId: "q_a__consolidate" });

// Sets the next answer.
const answer = (...relations: object[]) => fakeModel.addReply(JSON.stringify({ relations }));

const listed = (newNumber: number, candidate: number, relation = "SAME", reason = "why") => ({
  new: newNumber,
  candidate,
  relation,
  reason,
});

const userMessages = () =>
  fakeModel.sent.map((sent) => {
    if (!("chat" in sent)) throw new Error("Expected only chat calls.");
    return sent.chat.messages[1]!.content as string;
  });

describe("a good answer", () => {
  test("is read as note ids", async () => {
    answer(
      listed(1, 3, "SAME", "Both say it."),
      listed(2, 1, "UPDATES", "It moved."),
      listed(2, 2, "REMOVES", "It ended."),
    );
    expect(await label()).toEqual([
      { newNote: 100, candidate: 13, relation: "SAME", reason: "Both say it." },
      { newNote: 200, candidate: 12, relation: "UPDATES", reason: "It moved." },
      { newNote: 200, candidate: 100, relation: "REMOVES", reason: "It ended." },
    ]);
    expect(fakeModel.sent).toHaveLength(1);
  });

  test("may list nothing", async () => {
    answer();
    expect(await label()).toEqual([]);
  });

  test("may give several relations to one new note, and one candidate to several", async () => {
    answer(listed(1, 1), listed(1, 2), listed(2, 1)); // note 12 is candidate 2, then 1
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

  test("numbers the new notes and, under each, its candidates", async () => {
    answer();
    await label();
    expect(userMessages()).toEqual([
      `<new_note number="1">
Note 100.
<candidate number="1">Note 11.</candidate>
<candidate number="2">Note 12.</candidate>
<candidate number="3">Note 13.</candidate>
</new_note>

<new_note number="2">
Note 200.
<candidate number="1">Note 12.</candidate>
<candidate number="2">Note 100.</candidate>
</new_note>`,
    ]);
  });
});

describe("a bad answer", () => {
  const good = { relations: [listed(1, 1)] };
  const bad: [name: string, answer: unknown, why: string][] = [
    ["a new note that was not sent", { relations: [listed(3, 1)] }, "which was not sent"],
    ["new note 0", { relations: [listed(0, 1)] }, "which was not sent"],
    ["a candidate that was not sent", { relations: [listed(1, 4)] }, "which was not sent"],
    ["another new note's candidate", { relations: [listed(2, 3)] }, "which was not sent"],
    ["candidate 0", { relations: [listed(1, 0)] }, "which was not sent"],
    ["a good pair and an unknown one", { relations: [listed(1, 1), listed(9, 9)] }, "not sent"],
    ["a pair twice", { relations: [listed(1, 1), listed(2, 1), listed(1, 1)] }, "twice"],
    ["a pair twice, with other relations",
      { relations: [listed(1, 1), listed(1, 1, "UPDATES")] }, "twice"],
    ["an unknown relation", { relations: [listed(1, 1, "REPLACES")] }, "wrong shape"],
    ["UNRELATED", { relations: [listed(1, 1, "UNRELATED")] }, "wrong shape"],
    ["a note number as text", { relations: [{ ...listed(1, 1), new: "1" }] }, "wrong shape"],
    ["half a note", { relations: [listed(1.5, 1)] }, "wrong shape"],
    ["no reason", { relations: [{ new: 1, candidate: 1, relation: "SAME" }] }, "wrong shape"],
    ["another field", { relations: [{ ...listed(1, 1), sure: true }] }, "wrong shape"],
    ["a list", [listed(1, 1)], "wrong shape"],
    ["nothing", {}, "wrong shape"],
  ];
  const replies: [name: string, set: () => void, why: string][] = [
    ...bad.map(([name, value, why]): (typeof replies)[number] => [
      name,
      () => fakeModel.addReply(JSON.stringify(value)),
      why,
    ]),
    ["broken JSON", () => fakeModel.addReply('{"relations": ['), "not JSON"],
    ["no text", () => fakeModel.addReply(""), "not JSON"],
    [
      "a good answer that was cut off",
      () => fakeModel.addReply(JSON.stringify(good), {}, "length"),
      'stopped with "length"',
    ],
  ];

  test.each(replies)("with %s is refused and asked again", async (_, set) => {
    set();
    answer(listed(2, 2, "UPDATES"));
    expect(await label()).toEqual([
      { newNote: 200, candidate: 100, relation: "UPDATES", reason: "why" },
    ]);
    const [first, second] = fakeModel.sent;
    expect(fakeModel.sent).toHaveLength(2);
    expect(second).toEqual(first);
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
    answer(listed(1, 1));
    expect(await label()).toHaveLength(1);
  });

  test("is counted for each call on its own", async () => {
    const notes = Array.from({ length: 16 }, (_, i) => note(100 + i, 1)); // two calls
    for (let i = 0; i < 2; i++) {
      fakeModel.addReply("bad");
      fakeModel.addReply("bad");
      answer(listed(1, 1));
    }
    expect(await label(notes)).toMatchObject([{ newNote: 100 }, { newNote: 108 }]);
    expect(fakeModel.sent).toHaveLength(6);
  });
});

test("a call that fails is not asked again", async () => {
  // No reply is set, so the fake model fails.
  await expect(label()).rejects.toThrow("no reply is set");
  expect(fakeModel.sent).toHaveLength(1);
});

describe("the number of calls", () => {
  const numbered = () =>
    userMessages().map((text) => [...text.matchAll(/^Note (\d+)\.$/gm)].map(([, id]) => Number(id)));

  test("20 new notes make 3 calls, of at most 8", async () => {
    for (let call = 0; call < 3; call++) answer(listed(1, 1));
    const notes = Array.from({ length: 20 }, (_, i) => note(101 + i, 1));
    // The first note of each call.
    expect(await label(notes)).toMatchObject([
      { newNote: 101 },
      { newNote: 109 },
      { newNote: 117 },
    ]);
    expect(numbered()).toEqual([
      [101, 102, 103, 104, 105, 106, 107, 108],
      [109, 110, 111, 112, 113, 114, 115, 116],
      [117, 118, 119, 120],
    ]);
  });

  test("a note with no candidates makes no call", async () => {
    expect(await label([note(1)])).toEqual([]);
    expect(await label([])).toEqual([]);
    expect(fakeModel.sent).toEqual([]);
  });

  test("notes with no candidates are not sent along with the others", async () => {
    answer(listed(2, 1));
    const notes = Array.from({ length: 12 }, (_, i) => note(i, ...(i % 2 === 0 ? [50] : [])));
    expect(await label(notes)).toMatchObject([{ newNote: 2, candidate: 50 }]);
    expect(numbered()).toEqual([[0, 2, 4, 6, 8, 10]]);
  });
});
