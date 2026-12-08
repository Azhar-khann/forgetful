// The rules, with the fake model (spec sections 8 and 9).
import { eq } from "drizzle-orm";
import { describe, expect, test } from "vitest";
import { noteEvents, notes } from "../src/db/schema.ts";
import type { Fact } from "../src/extract/request.ts";
import { fakeModel } from "../src/models/fake.ts";
import type { MemoryConfig } from "../src/rules/config.ts";
import { effectiveStrength, searchScore } from "../src/rules/strength.ts";
import {
  BOTH,
  call,
  connection,
  createMemory,
  DECAY,
  REINFORCE,
  saveSession,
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

async function endOfDay(userId: string, time: string) {
  const { status, body } = await call("POST", `/users/${userId}/end-of-day`, { time });
  expect(status).toBe(200);
  return body;
}

async function history(userId: string, noteId: number) {
  const { status, body } = await call("GET", `/users/${userId}/notes/${noteId}/history`);
  expect(status).toBe(200);
  return body;
}

const chat = (label: string, timestamp: string, ...messages: string[]) => ({
  label,
  timestamp,
  turns: messages.map((content, i) => ({ role: i % 2 === 0 ? "user" : "assistant", content })),
});

const fact = (text: string): Fact => ({ text, kind: "user_fact", messages: [1] });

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

describe("decay", () => {
  const start = "2023-03-01T10:00:00";

  // A memory whose clock is at the start, with one note made then.
  async function memoryWithNote(id: string, config: MemoryConfig) {
    await createMemory(id, config);
    await endOfDay(id, start);
    return addNote(id, { text: "the note", createdAt: start });
  }

  test("a note fades at the end of the first day its effective strength is below 0.2", async () => {
    const id = await memoryWithNote(A, DECAY);

    // The end of 18 April: 0.201.
    expect(await endOfDay(A, "2023-04-19T00:00:00")).toEqual({ days_ended: 49, faded: 0 });
    expect((await history(A, id)).note).toMatchObject({ status: "active" });
    // Later on 19 April it is already below 0.2, but the day has not ended.
    expect(await endOfDay(A, "2023-04-19T23:59:59")).toEqual({ days_ended: 0, faded: 0 });

    expect(await endOfDay(A, "2023-04-20T00:00:00")).toEqual({ days_ended: 1, faded: 1 });
    expect(await history(A, id)).toMatchObject({
      note: { status: "faded", strength: 1, last_touched_at: start },
      events: [
        {
          event: "faded",
          sim_time: "2023-04-20T00:00:00",
          details: {
            day: "2023-04-19",
            effective_strength: expect.closeTo(0.195, 3),
            strength: 1,
            last_touched_at: start,
          },
        },
      ],
    });
    // It fades once.
    expect(await endOfDay(A, "2023-05-20T00:00:00")).toEqual({ days_ended: 30, faded: 0 });
    expect((await history(A, id)).events).toHaveLength(1);
  });

  test("a note fades on the same day when the clock jumps past it", async () => {
    const id = await memoryWithNote(A, DECAY);
    expect(await endOfDay(A, "2023-06-01T09:00:00")).toEqual({ days_ended: 92, faded: 1 });
    expect((await history(A, id)).events).toMatchObject([
      { sim_time: "2023-04-20T00:00:00", details: { day: "2023-04-19" } },
    ]);
  });

  test("a stronger note, or one touched later, fades later", async () => {
    await createMemory(A, DECAY);
    await endOfDay(A, start);
    const strong = await addNote(A, { text: "strong", createdAt: start, strength: 2 });
    const touched = await addNote(A, {
      text: "touched",
      createdAt: start,
      lastTouchedAt: "2023-03-11T10:00:00",
    });
    await endOfDay(A, "2023-06-01T09:00:00");
    // One more half-life, and 10 more days.
    expect((await history(A, strong)).events).toMatchObject([{ details: { day: "2023-05-10" } }]);
    expect((await history(A, touched)).events).toMatchObject([{ details: { day: "2023-04-29" } }]);
  });

  test("a faded note is never returned", async () => {
    await memoryWithNote(A, DECAY);
    await addNote(A, { text: "newer", createdAt: "2023-04-01T10:00:00", embedding: vectorAt(0.1) });
    const found = async (time: string) => (await search(A, time)).map(({ text }) => text);

    await endOfDay(A, "2023-04-19T12:00:00");
    expect((await found("2023-04-19T12:00:00")).sort()).toEqual(["newer", "the note"]);
    await endOfDay(A, "2023-04-20T12:00:00");
    expect(await found("2023-04-20T12:00:00")).toEqual(["newer"]);
  });

  test("a later chat fades old notes too, and only those of its own memory", async () => {
    const old = await memoryWithNote(A, DECAY);
    const other = await memoryWithNote(B, DECAY);
    await saveSession(A, chat("s02", "2023-05-01T10:00:00", "Hello"), [fact("new")]);

    expect((await history(A, old)).note).toMatchObject({ status: "faded" });
    expect((await history(B, other)).note).toMatchObject({ status: "active" });
    const { body } = await call("GET", `/users/${A}/stats`);
    expect(body).toMatchObject({
      clock: "2023-05-01T10:00:00",
      notes: { active: 1, faded: 1, total: 2 },
      active_messages: { s02: [1] },
    });
  });

  test("nothing fades in a memory whose chats all fall on one day", async () => {
    // Even with the shortest half-life, a day has to end first.
    const config = { w: 0.5, decay: { half_life_days: 0.001, fade_cutoff: 0.2 } };
    await createMemory(A, config);
    for (const hour of ["08", "12", "23"]) {
      await saveSession(A, chat(`s${hour}`, `2023-03-01T${hour}:00:00`, "Hello"), [
        fact(`at ${hour}`),
      ]);
    }
    expect(await endOfDay(A, "2023-03-01T23:59:00")).toEqual({ days_ended: 0, faded: 0 });
    expect(await connection.db.$count(notes, eq(notes.status, "active"))).toBe(3);
  });

  test("nothing ever fades when decay is off", async () => {
    for (const [id, config] of [
      [A, REINFORCE],
      [B, {}],
    ] as const) {
      await memoryWithNote(id, config);
      expect(await endOfDay(id, "2024-03-01T10:00:00")).toEqual({ days_ended: 366, faded: 0 });
    }
    expect(await connection.db.$count(notes, eq(notes.status, "active"))).toBe(2);
    expect(await connection.db.$count(noteEvents)).toBe(0);
  });

  test("notes fade with decay and reinforcement both on", async () => {
    const id = await memoryWithNote(A, BOTH);
    expect(await endOfDay(A, "2023-04-20T00:00:00")).toEqual({ days_ended: 50, faded: 1 });
    expect((await history(A, id)).note).toMatchObject({ status: "faded" });
  });
});
