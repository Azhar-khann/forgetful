// Finding a new note's candidates for consolidation (spec section 8.3, step 1).
import { describe, expect, test } from "vitest";
import { notes } from "../src/db/schema.ts";
import { EMBEDDING_SIZE } from "../src/models/types.ts";
import { findCandidates, type NoteText } from "../src/rules/candidates.ts";
import { connection, createMemory, useTestApp, vectorAt } from "./testApp.ts";

useTestApp();

const A = "q_a__consolidate";
const B = "q_b__consolidate";

type Values = Partial<typeof notes.$inferInsert>;

// Saves a note whose similarity to a note at vectorAt(1) is the one given.
async function add(text: string, similarity: number, values: Values = {}): Promise<NoteText> {
  const [saved] = await connection.db
    .insert(notes)
    .values({
      userId: A,
      text,
      kind: "user_fact",
      embedding: vectorAt(similarity),
      createdAt: "2023-03-01T10:00:00",
      lastTouchedAt: "2023-03-01T10:00:00",
      sourceSessions: ["s01"],
      ...values,
    })
    .returning({ id: notes.id });
  return { id: saved!.id, text };
}

async function candidatesOf(...newNotes: NoteText[]) {
  const limits = { threshold: 0.6, limit: 10 };
  return findCandidates(connection.db, { id: A }, newNotes, limits);
}

const texts = (found: { text: string }[]) => found.map(({ text }) => text);

describe("a new note's candidates", () => {
  test("include the older note that it repeats", async () => {
    await createMemory(A);
    const older = await add("On 2023-03-01 the user said they have a bike.", 0.9);
    await add("On 2023-03-01 the user said they like tea.", 0.1);
    const newer = await add("On 2023-03-09 the user said they own a bike.", 1, {
      createdAt: "2023-03-09T10:00:00",
    });
    expect(await candidatesOf(newer)).toEqual([
      { ...newer, candidates: [{ ...older, similarity: expect.closeTo(0.9, 6) }] },
    ]);
  });

  test("are only notes with a lower id, even when others have an earlier date", async () => {
    await createMemory(A);
    const first = await add("first", 0.9);
    const middle = await add("middle", 1);
    await add("later", 0.9, { createdAt: "2023-01-01T10:00:00" });
    const found = await candidatesOf(middle);
    expect(texts(found[0]!.candidates)).toEqual(["first"]);
    expect((await candidatesOf(first))[0]!.candidates).toEqual([]);
  });

  test("include the notes before it in the same list", async () => {
    await createMemory(A);
    const one = await add("one", 0.9);
    const two = await add("two", 0.9);
    const three = await add("three", 1);
    const found = await candidatesOf(one, two, three);
    expect(found.map((note) => [note.text, texts(note.candidates)])).toEqual([
      ["one", []],
      ["two", ["one"]],
      ["three", ["one", "two"]],
    ]);
  });

  test("are only active notes of the same memory", async () => {
    await createMemory(A);
    await createMemory(B);
    await add("active", 0.7);
    for (const status of ["faded", "merged", "superseded", "removed"] as const) {
      await add(status, 0.9, { status });
    }
    await add("of another memory", 0.9, { userId: B });
    const newer = await add("newer", 1);
    expect(texts((await candidatesOf(newer))[0]!.candidates)).toEqual(["active"]);
    // Nor are the notes of a memory candidates for a note of another one.
    const found = await findCandidates(connection.db, { id: B }, [newer], {
      threshold: 0.6,
      limit: 10,
    });
    expect(found[0]!.candidates).toEqual([]);
  });

  test("have at least the threshold's similarity: 0.60 is kept and 0.59 is not", async () => {
    await createMemory(A);
    // Exactly 0.6: its length is 5.
    const exact = [3, 4, ...Array<number>(EMBEDDING_SIZE - 2).fill(0)];
    await add("at 0.60", 0, { embedding: exact });
    await add("at 0.59", 0.59);
    const newer = await add("newer", 1);
    const [found] = await candidatesOf(newer);
    expect(found!.candidates).toMatchObject([{ text: "at 0.60", similarity: 0.6 }]);
  });

  test("are at most 10, the most similar first, then by id", async () => {
    await createMemory(A);
    await add("0.80, first", 0.8);
    for (let i = 0; i < 9; i++) await add(`0.6${i}`, 0.6 + i / 100 + 0.001);
    await add("0.95", 0.95);
    await add("0.80, second", 0.8);
    const newer = await add("newer", 1);
    expect(texts((await candidatesOf(newer))[0]!.candidates)).toEqual([
      "0.95",
      "0.80, first",
      "0.80, second",
      ...["0.68", "0.67", "0.66", "0.65", "0.64", "0.63", "0.62"],
    ]);
  });

  test("are found for no notes at all", async () => {
    expect(await candidatesOf()).toEqual([]);
  });
});
