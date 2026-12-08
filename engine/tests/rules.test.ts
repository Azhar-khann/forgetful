// The rules, with the fake model (spec sections 8 and 9).
import { describe, expect, test } from "vitest";
import { notes } from "../src/db/schema.ts";
import { fakeModel } from "../src/models/fake.ts";
import { effectiveStrength, searchScore } from "../src/rules/strength.ts";
import {
  call,
  connection,
  createMemory,
  DECAY,
  REINFORCE,
  useTestApp,
  vectorAt,
} from "./testApp.ts";

useTestApp();

const A = "q_a__decay";
const B = "q_b__plain";

// Adds a note directly, without a chat.
async function addNote(
  userId: string,
  values: Partial<typeof notes.$inferInsert> & { text: string },
): Promise<number> {
  const createdAt = values.createdAt ?? "2023-03-01T10:00:00";
  const [saved] = await connection.db
    .insert(notes)
    .values({
      userId,
      kind: "user_fact",
      embedding: vectorAt(0.5),
      createdAt,
      lastTouchedAt: createdAt,
      sourceSessions: ["s01"],
      ...values,
    })
    .returning({ id: notes.id });
  return saved!.id;
}

interface Found {
  text: string;
  similarity: number;
  score: number;
}

async function search(userId: string, time: string): Promise<Found[]> {
  fakeModel.setVector("the question", vectorAt(1));
  const { status, body } = await call("POST", `/users/${userId}/search`, {
    query: "the question",
    time,
  });
  expect(status).toBe(200);
  return body.notes.map(({ text, similarity, score }: Found) => ({ text, similarity, score }));
}

describe("effective strength", () => {
  const note = { strength: 1, lastTouchedAt: "2023-03-01T10:00:00" };

  test("halves with each half-life when decay is on, counting days as fractions", () => {
    for (const [time, expected] of [
      ["2023-03-01T10:00:00", 1],
      ["2023-03-11T22:00:00", 0.5 ** 0.5], // 10.5 days
      ["2023-03-22T10:00:00", 0.5], // 21 days
      ["2023-04-12T10:00:00", 0.25], // 42 days
    ] as const) {
      expect(effectiveStrength(note, time, DECAY)).toBeCloseTo(expected, 12);
      expect(effectiveStrength({ ...note, strength: 1.6 }, time, DECAY)).toBeCloseTo(
        1.6 * expected,
        12,
      );
    }
  });

  test("is the stored strength when decay is off", () => {
    for (const config of [{}, REINFORCE]) {
      expect(effectiveStrength(note, "2024-03-01T10:00:00", config)).toBe(1);
      expect(effectiveStrength({ ...note, strength: 1.6 }, "2024-03-01T10:00:00", config)).toBe(1.6);
    }
  });
});

describe("the search score", () => {
  test("is similarity × (1 − w + w × effective strength)", () => {
    expect(searchScore(0.48, 1.6, REINFORCE)).toBeCloseTo(0.624, 12);
    expect(searchScore(0.5, 1, REINFORCE)).toBe(0.5);
    expect(searchScore(0.4, 0.5, DECAY)).toBeCloseTo(0.3, 12);
    expect(searchScore(0.4, 0, DECAY)).toBeCloseTo(0.2, 12);
    expect(searchScore(0.4, 0.5, { ...DECAY, w: 1 })).toBeCloseTo(0.2, 12);
  });

  test("is the similarity in plain", () => {
    expect(searchScore(0.4321, 1.6, {})).toBe(0.4321);
  });

  test("puts a stronger note before a slightly more similar one", async () => {
    await createMemory(A, REINFORCE);
    await addNote(A, { text: "more similar", embedding: vectorAt(0.5) });
    await addNote(A, { text: "stronger", embedding: vectorAt(0.48), strength: 1.6 });
    const found = await search(A, "2023-03-01T12:00:00");
    expect(found).toEqual([
      { text: "stronger", similarity: expect.closeTo(0.48, 6), score: expect.closeTo(0.624, 6) },
      { text: "more similar", similarity: expect.closeTo(0.5, 6), score: expect.closeTo(0.5, 6) },
    ]);
  });

  test("with decay on, counts a note untouched for 21 days at half strength", async () => {
    await createMemory(A, DECAY);
    await addNote(A, { text: "old", createdAt: "2023-03-01T10:00:00", embedding: vectorAt(0.6) });
    await addNote(A, { text: "new", createdAt: "2023-03-22T10:00:00", embedding: vectorAt(0.5) });
    expect(await search(A, "2023-03-22T10:00:00")).toEqual([
      { text: "new", similarity: expect.closeTo(0.5, 6), score: expect.closeTo(0.5, 6) },
      // 0.6 × (0.5 + 0.5 × 0.5)
      { text: "old", similarity: expect.closeTo(0.6, 6), score: expect.closeTo(0.45, 6) },
    ]);
  });

  test("ranks every note before taking the top ones", async () => {
    await createMemory(A, REINFORCE);
    for (let i = 0; i < 40; i++) {
      await addNote(A, { text: `weak ${i}`, embedding: vectorAt(0.5 + i / 1000) });
    }
    await addNote(A, { text: "strong", embedding: vectorAt(0.4), strength: 2 });
    const found = await search(A, "2023-03-01T12:00:00");
    expect(found).toHaveLength(30);
    expect(found[0]).toMatchObject({ text: "strong", score: expect.closeTo(0.6, 6) });
    expect(found[1]).toMatchObject({ text: "weak 39" });
  });

  test("with w = 0 gives exactly the order and numbers of plain", async () => {
    await createMemory(A, { ...DECAY, w: 0 });
    await createMemory(B);
    // Strengths and ages that would change the order if they counted.
    for (const userId of [A, B]) {
      for (let i = 0; i < 35; i++) {
        await addNote(userId, {
          text: `note ${i}`,
          embedding: vectorAt(((i * 17) % 35) / 50 + 0.1, 1 + (i % 5)),
          strength: 1 + ((i * 7) % 11) / 10,
          createdAt: `2023-03-${String(1 + (i % 28)).padStart(2, "0")}T10:00:00`,
        });
      }
      // Equally similar, so the id decides.
      await addNote(userId, { text: "tie, saved first", embedding: vectorAt(0.9) });
      await addNote(userId, { text: "tie, saved second", embedding: vectorAt(0.9), strength: 2 });
    }
    const plain = await search(B, "2023-04-01T10:00:00");
    expect(plain).toHaveLength(30);
    expect(plain.slice(0, 2).map(({ text }) => text)).toEqual([
      "tie, saved first",
      "tie, saved second",
    ]);
    for (const { similarity, score } of plain) expect(score).toBe(similarity);
    expect(await search(A, "2023-04-01T10:00:00")).toEqual(plain);
  });
});
