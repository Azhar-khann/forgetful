// The rules, with the fake model (spec sections 8 and 9).
import { eq } from "drizzle-orm";
import { describe, expect, test, vi } from "vitest";
import { extractions, noteEvents, notes, usage } from "../src/db/schema.ts";
import type { Fact } from "../src/extract/request.ts";
import { fakeModel } from "../src/models/fake.ts";
import { EMBEDDING_SIZE } from "../src/models/types.ts";
import type { MemoryConfig } from "../src/rules/config.ts";
import { cutToBytes, messagesToSearch } from "../src/rules/reinforcement.ts";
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

describe("reinforcement", () => {
  const start = "2023-03-01T10:00:00";
  const later = "2023-03-05T10:00:00";
  const R = "q_a__reinforce";

  // A user message at vectorAt(1), so a note at vectorAt(s) has similarity s to it.
  const hello = "Hello";
  const reachesNotes = () => fakeModel.setVector(hello, vectorAt(1));
  // Facts the messages do not find and that repeat nothing, unless given another vector.
  function factAt(text: string, vector: number[]): Fact {
    fakeModel.setVector(text, vector);
    return fact(text);
  }
  const reinforced = async (userId: string, noteId: number) =>
    (await history(userId, noteId)).events
      .filter(({ event }: { event: string }) => event === "reinforced")
      .map(({ details }: { details: object }) => details);

  describe("found by search", () => {
    test("raises the note's strength and restarts its clock", async () => {
      await createMemory(R, REINFORCE);
      const id = await addNote(R, { text: "note", createdAt: start, embedding: vectorAt(0.4) });
      reachesNotes();
      await saveSession(R, chat("s02", later, hello), []);

      const { note, events } = await history(R, id);
      expect(note).toMatchObject({ strength: 1.1, last_touched_at: later, status: "active" });
      expect(events).toEqual([
        {
          id: expect.any(Number),
          event: "reinforced",
          sim_time: later,
          details: {
            by: "search",
            message: 1,
            similarity: expect.closeTo(0.4, 6),
            score: expect.closeTo(0.4, 6),
            before: 1,
            after: 1.1,
          },
        },
      ]);
    });

    test("touches a note once for each user message that finds it, in order", async () => {
      await createMemory(R, REINFORCE);
      const id = await addNote(R, { text: "note", createdAt: start, embedding: vectorAt(0.4) });
      fakeModel.setVector("first", vectorAt(1));
      fakeModel.setVector("second", vectorAt(1));
      // Messages 1 and 3 are the user's, message 2 the assistant's.
      await saveSession(R, chat("s02", later, "first", "a reply", "second"), []);

      expect(await reinforced(R, id)).toMatchObject([
        { by: "search", message: 1, score: expect.closeTo(0.4, 6), before: 1, after: 1.1 },
        // The second search already counts the first touch: 0.4 × (0.5 + 0.5 × 1.1).
        { by: "search", message: 3, score: expect.closeTo(0.42, 6), before: 1.1 },
      ]);
      expect((await history(R, id)).note.strength).toBeCloseTo(1.2, 12);
      // The user's messages, embedded in one call under their own phase.
      expect(fakeModel.sent.slice(1)).toEqual([{ embed: ["first", "second"] }]);
      expect(await connection.db.select().from(usage).orderBy(usage.id)).toMatchObject([
        { userId: R, phase: "extract" },
        { userId: R, phase: "reinforce" },
      ]);
    });

    test("touches only the top 5, ranked by the version's own score", async () => {
      await createMemory(R, REINFORCE);
      const ids: Record<string, number> = {};
      for (const [text, similarity, strength] of [
        ["sixth", 0.45, 1],
        ["fifth", 0.46, 1],
        ["fourth", 0.47, 1],
        ["second", 0.5, 1],
        ["first", 0.48, 1.6],
        ["third", 0.49, 1],
      ] as const) {
        const embedding = vectorAt(similarity);
        ids[text] = await addNote(R, { text, createdAt: start, embedding, strength });
      }
      reachesNotes();
      await saveSession(R, chat("s02", later, hello), []);

      const after: Record<string, number> = {};
      for (const [text, id] of Object.entries(ids)) {
        after[text] = (await history(R, id)).note.strength;
      }
      expect(after).toEqual({
        first: expect.closeTo(1.7, 12),
        second: 1.1,
        third: 1.1,
        fourth: 1.1,
        fifth: 1.1,
        sixth: 1,
      });
      expect(await reinforced(R, ids.first!)).toMatchObject([{ score: expect.closeTo(0.624, 6) }]);
    });

    describe("needs a similarity of at least the minimum", () => {
      const strengthOf = async (id: number) => (await history(R, id)).note.strength;

      test("0.30 is enough, and 0.29 is not, even for a note that would rank first", async () => {
        await createMemory(R, REINFORCE);
        const strong = await addNote(R, { text: "strong", embedding: vectorAt(0.29), strength: 1.9 });
        // Exactly 0.3: its length is 10.
        const exact = [3, 9, 3, 1, ...Array<number>(EMBEDDING_SIZE - 4).fill(0)];
        const enough = await addNote(R, { text: "enough", embedding: exact });
        reachesNotes();
        // 0.29 × 1.45 is more than 0.3.
        expect((await search(R, start)).map(({ text }) => text)).toEqual(["strong", "enough"]);

        await saveSession(R, chat("s02", later, hello), []);
        expect(await strengthOf(strong)).toBe(1.9);
        expect(await reinforced(R, strong)).toEqual([]);
        expect(await strengthOf(enough)).toBe(1.1);
        expect(await reinforced(R, enough)).toMatchObject([
          { by: "search", similarity: expect.closeTo(0.3, 12) },
        ]);
      });

      test("the notes below it do not take up any of the 5 places", async () => {
        await createMemory(R, REINFORCE);
        const below = [];
        for (let i = 0; i < 6; i++) {
          below.push(await addNote(R, { text: "below", embedding: vectorAt(0.29), strength: 2 }));
        }
        const above = await addNote(R, { text: "above", embedding: vectorAt(0.31) });
        reachesNotes();
        await saveSession(R, chat("s02", later, hello), []);
        expect(await strengthOf(above)).toBe(1.1);
        for (const id of below) expect(await reinforced(R, id)).toEqual([]);
      });

      test("a message with no note that similar touches nothing", async () => {
        await createMemory(R, REINFORCE);
        await addNote(R, { text: "one", createdAt: start, embedding: vectorAt(0.29) });
        await addNote(R, { text: "two", createdAt: start, embedding: vectorAt(-0.5), strength: 2 });
        reachesNotes();
        await saveSession(R, chat("s02", later, hello), []);
        expect(await connection.db.$count(noteEvents)).toBe(0);
        expect(await connection.db.select().from(notes).orderBy(notes.id)).toMatchObject(
          [1, 2].map((strength) => ({ strength, lastTouchedAt: start.replace("T", " ") })),
        );
      });
    });

    test("skips empty messages, and still numbers the others by their place", async () => {
      await createMemory(R, REINFORCE);
      const id = await addNote(R, { text: "note", createdAt: start });
      reachesNotes();
      await saveSession(R, chat("s02", later, "", "", hello, "a reply", ""), []);
      expect(await reinforced(R, id)).toMatchObject([{ message: 3 }]);
      expect(fakeModel.sent.slice(1)).toEqual([{ embed: [hello] }]);

      // With nothing to embed, no call is made.
      fakeModel.reset();
      await saveSession(R, chat("s03", later, "", "a reply"), []);
      expect(fakeModel.sent).toHaveLength(1);
    });

    test("sends at most 8,000 bytes of a long message", async () => {
      await createMemory(R, REINFORCE);
      const long = `a${"é".repeat(9_999)}b`; // 20,000 bytes
      await saveSession(R, chat("s02", later, long), []);
      // 1 byte, then 2 for each é: 8,000 bytes would end inside one.
      expect(fakeModel.sent.slice(1)).toEqual([{ embed: [`a${"é".repeat(3_999)}`] }]);
    });

    test.each([
      ["one byte", "x"],
      ["two bytes", "é"],
      ["three bytes", "€"],
      ["four bytes", "😀"],
    ])("cuts characters of %s without breaking one", (_, character) => {
      for (const before of ["", "a", "ab", "abc"]) {
        const text = before + character.repeat(20_000);
        const cut = cutToBytes(text, 8_000);
        const size = Buffer.byteLength(cut);
        expect(size).toBeLessThanOrEqual(8_000);
        expect(size).toBeGreaterThan(8_000 - Buffer.byteLength(character));
        expect(text.startsWith(cut)).toBe(true);
        expect((cut.length - before.length) % character.length).toBe(0);
      }
      const short = character.repeat(8_000 / Buffer.byteLength(character));
      expect(cutToBytes(short, 8_000)).toBe(short); // exactly 8,000 bytes
    });

    test("searches with the user's messages only", () => {
      const turns = [
        { role: "assistant", content: "Hi" },
        { role: "user", content: "One" },
        { role: "user", content: "" },
        { role: "assistant", content: "Two" },
        { role: "user", content: "x".repeat(9_000) },
      ];
      expect(messagesToSearch(turns)).toEqual([
        { number: 2, text: "One" },
        { number: 5, text: "x".repeat(8_000) },
      ]);
    });
  });

  describe("mentioned again", () => {
    test("raises the strength of a note that a new fact repeats", async () => {
      await createMemory(R, REINFORCE);
      const id = await addNote(R, { text: "note", createdAt: start, embedding: vectorAt(1) });
      await saveSession(R, chat("s02", later, ""), [factAt("repeat", vectorAt(0.9))]);

      const { note, events } = await history(R, id);
      expect(note).toMatchObject({ strength: 1.5, last_touched_at: later, status: "active" });
      const [newNote] = await connection.db.select().from(notes).where(eq(notes.text, "repeat"));
      expect(events).toMatchObject([
        {
          event: "reinforced",
          sim_time: later,
          details: {
            by: "repeat",
            new_note: newNote!.id,
            similarity: expect.closeTo(0.9, 6),
            before: 1,
            after: 1.5,
          },
        },
      ]);
      // The new fact is a note of its own.
      expect(newNote).toMatchObject({ strength: 1, status: "active" });
    });

    test("needs a similarity at or above the threshold", async () => {
      // Two notes at right angles to the fact have a similarity of exactly 0.
      const at = { w: 0.5, reinforcement: { ...REINFORCE.reinforcement, same_fact_threshold: 0 } };
      for (const [memory, config, similarity, strength] of [
        ["below", REINFORCE, 0.84, 1],
        ["above", REINFORCE, 0.86, 1.5],
        ["at", at, 0, 1.5],
      ] as const) {
        await createMemory(memory, config);
        const id = await addNote(memory, { text: "note", embedding: vectorAt(1) });
        const text = `${memory} repeat`;
        await saveSession(memory, chat("s02", later, "", memory), [
          factAt(text, vectorAt(similarity)),
        ]);
        expect((await history(memory, id)).note.strength, memory).toBe(strength);
      }
    });

    test("gives a note one +0.5 for a chat, however many facts repeat it", async () => {
      await createMemory(R, REINFORCE);
      const id = await addNote(R, { text: "note", createdAt: start, embedding: vectorAt(1) });
      await saveSession(R, chat("s02", later, ""), [
        factAt("close", vectorAt(0.9, 1)),
        factAt("closest", vectorAt(0.95, 2)),
        factAt("close too", vectorAt(0.87, 3)),
      ]);
      const [closest] = await connection.db.select().from(notes).where(eq(notes.text, "closest"));
      expect((await history(R, id)).note.strength).toBe(1.5);
      expect(await reinforced(R, id)).toMatchObject([
        { by: "repeat", new_note: closest!.id, similarity: expect.closeTo(0.95, 6) },
      ]);

      // The next chat gives another.
      await saveSession(R, chat("s03", later, "", "more"), [factAt("again", vectorAt(0.99))]);
      expect((await history(R, id)).note.strength).toBe(2);
    });

    test("one fact can repeat several notes", async () => {
      await createMemory(R, REINFORCE);
      const one = await addNote(R, { text: "one", embedding: vectorAt(0.95, 1) });
      const two = await addNote(R, { text: "two", embedding: vectorAt(0.95, 2) });
      await saveSession(R, chat("s02", later, ""), [factAt("repeat", vectorAt(1))]);
      for (const id of [one, two]) expect((await history(R, id)).note.strength).toBe(1.5);
    });
  });

  test("strength never passes the cap of 2", async () => {
    await createMemory(R, REINFORCE);
    const found = await addNote(R, { text: "found", embedding: vectorAt(0.5, 1), strength: 1.95 });
    const repeated = await addNote(R, { text: "repeated", embedding: vectorAt(0.4, 2), strength: 1.8 });
    reachesNotes();
    await saveSession(R, chat("s02", later, hello), [factAt("repeat", vectorAt(0.4, 2))]);
    expect(await reinforced(R, found)).toMatchObject([{ by: "search", before: 1.95, after: 2 }]);
    // Found by the message too.
    expect(await reinforced(R, repeated)).toMatchObject([
      { by: "search", before: 1.8, after: expect.closeTo(1.9, 12) },
      { by: "repeat", before: expect.closeTo(1.9, 12), after: 2 },
    ]);
    for (const id of [found, repeated]) expect((await history(R, id)).note.strength).toBe(2);
  });

  describe("with decay on as well", () => {
    test("a touch adds to what is left of the strength", async () => {
      await createMemory(A, BOTH);
      const found = await addNote(A, { text: "found", createdAt: start, embedding: vectorAt(0.5) });
      reachesNotes();
      // 42 days later, two half-lives.
      await saveSession(A, chat("s02", "2023-04-12T10:00:00", hello), []);
      expect(await reinforced(A, found)).toMatchObject([
        { by: "search", before: expect.closeTo(0.25, 12), after: expect.closeTo(0.35, 12) },
      ]);
      const { note } = await history(A, found);
      expect(note.strength).toBeCloseTo(0.35, 12);
      expect(note.last_touched_at).toBe("2023-04-12T10:00:00");

      await createMemory(B, BOTH);
      const repeated = await addNote(B, { text: "note", createdAt: start, embedding: vectorAt(1) });
      await saveSession(B, chat("s02", "2023-04-12T10:00:00", ""), [
        factAt("repeat", vectorAt(0.9)),
      ]);
      expect((await history(B, repeated)).note.strength).toBeCloseTo(0.75, 12);
    });

    test("a touched note fades later", async () => {
      await createMemory(A, BOTH);
      const id = await addNote(A, { text: "note", createdAt: start, embedding: vectorAt(0.5) });
      reachesNotes();
      await saveSession(A, chat("s02", "2023-04-12T10:00:00", hello), []);
      // From 0.35 it takes 16.95 days to reach 0.2.
      await endOfDay(A, "2023-06-01T00:00:00");
      expect((await history(A, id)).events.at(-1)).toMatchObject({
        event: "faded",
        details: { day: "2023-04-29", strength: expect.closeTo(0.35, 12) },
      });
    });

    test("a faded note is never touched", async () => {
      await createMemory(A, BOTH);
      await endOfDay(A, start);
      const id = await addNote(A, { text: "note", createdAt: start, embedding: vectorAt(1) });
      reachesNotes();
      // It fades as the clock moves to this chat, which would otherwise touch it twice.
      await saveSession(A, chat("s02", "2023-06-01T10:00:00", hello), [
        factAt("repeat", vectorAt(1)),
      ]);
      expect((await history(A, id)).note).toMatchObject({ status: "faded", strength: 1 });
      expect(await reinforced(A, id)).toEqual([]);
    });
  });

  describe("only touches notes saved before the chat", () => {
    test("a chat never strengthens its own notes", async () => {
      await createMemory(R, REINFORCE);
      reachesNotes();
      // Two facts that say the same as each other and as the message.
      await saveSession(R, chat("s01", start, hello), [
        factAt("one", vectorAt(1)),
        factAt("two", vectorAt(1)),
      ]);
      expect(await connection.db.select().from(notes)).toMatchObject([
        { strength: 1 },
        { strength: 1 },
      ]);
      expect(await connection.db.$count(noteEvents, eq(noteEvents.event, "reinforced"))).toBe(0);
    });

    test("a second chat with the same timestamp strengthens the first one's", async () => {
      await createMemory(R, REINFORCE);
      reachesNotes();
      await saveSession(R, chat("s01", start, "Hi"), [factAt("one", vectorAt(1))]);
      await saveSession(R, chat("s02", start, hello), [factAt("two", vectorAt(1))]);

      const [one, two] = await connection.db.select().from(notes).orderBy(notes.id);
      expect(await reinforced(R, one!.id)).toMatchObject([
        { by: "search", before: 1, after: 1.1 },
        { by: "repeat", before: 1.1, after: 1.6, new_note: two!.id },
      ]);
      expect(one).toMatchObject({ strength: 1.6 });
      expect(two).toMatchObject({ strength: 1 });
    });

    test("and only those of its own memory", async () => {
      await createMemory(R, REINFORCE);
      await createMemory(B, REINFORCE);
      const id = await addNote(B, { text: "note", embedding: vectorAt(1) });
      reachesNotes();
      await saveSession(R, chat("s01", start, hello), [factAt("repeat", vectorAt(1))]);
      expect((await history(B, id)).note.strength).toBe(1);
    });
  });

  test("adds and removes no notes: there are as many as with plain", async () => {
    const { db } = connection;
    reachesNotes();
    const saved = [];
    for (const [id, config] of [
      [R, REINFORCE],
      [B, {}],
    ] as const) {
      await createMemory(id, config);
      await db.delete(extractions); // so that both memories extract the same chats
      for (const [label, texts] of [
        ["s01", ["a", "b"]],
        ["s02", ["b again", "c"]],
        ["s03", ["b once more"]],
      ] as const) {
        const facts = texts.map((text) => factAt(text, vectorAt(text.startsWith("b") ? 1 : 0.1)));
        await saveSession(id, chat(label, later, hello, label), facts);
      }
      const { text, status } = notes;
      saved.push(
        await db.select({ text, status }).from(notes).where(eq(notes.userId, id)).orderBy(notes.id),
      );
    }
    const [reinforce, plain] = saved;
    expect(reinforce).toHaveLength(5);
    expect(reinforce!.every(({ status }) => status === "active")).toBe(true);
    expect(reinforce).toEqual(plain);
    expect(await db.$count(noteEvents, eq(noteEvents.event, "reinforced"))).not.toBe(0);
  });

  test("is counted in the stats", async () => {
    await createMemory(R, REINFORCE);
    await addNote(R, { text: "note", embedding: vectorAt(0.92), sourceMessages: ["s01:1"] });
    reachesNotes();
    await saveSession(R, chat("s02", later, hello), [factAt("repeat", vectorAt(0.92))]);
    const { body } = await call("GET", `/users/${R}/stats`);
    expect(body).toMatchObject({
      notes: { active: 2, total: 2 },
      reinforcement: {
        search: {
          touches: 1,
          strength_added: expect.closeTo(0.1, 12),
          similarity_bands: { "0.9": 1 },
        },
        repeat: { touches: 1, strength_added: expect.closeTo(0.5, 12) },
      },
      usage: { reinforce: { calls: 1 } },
    });
  });

  test("saves nothing when the call to embed the messages fails", async () => {
    vi.spyOn(console, "error").mockImplementationOnce(() => {});
    await createMemory(R, REINFORCE);
    const id = await addNote(R, { text: "note" });
    // No facts, so the messages' embedding is the only one.
    vi.spyOn(fakeModel, "embed").mockRejectedValueOnce(new Error("embedding failed"));
    fakeModel.addReply(JSON.stringify({ facts: [] }));
    expect(await call("POST", `/users/${R}/sessions`, chat("s02", later, hello))).toEqual({
      status: 500,
      body: { error: "embedding failed" },
    });
    expect((await history(R, id)).events).toEqual([]);
    expect((await call("GET", `/users/${R}/stats`)).body).toMatchObject({ clock: null });
  });

  test("does nothing when it is off", async () => {
    for (const [id, config] of [
      [A, DECAY],
      [B, {}],
    ] as const) {
      await createMemory(id, config);
      const noteId = await addNote(id, { text: "note", createdAt: start, embedding: vectorAt(1) });
      reachesNotes();
      fakeModel.sent.length = 0;
      await saveSession(id, chat("s02", later, hello, id), [factAt("repeat", vectorAt(1))]);
      expect((await history(id, noteId)).note).toMatchObject({
        strength: 1,
        last_touched_at: start,
      });
      // Extraction and the facts, but not the messages.
      expect(fakeModel.sent.slice(1)).toEqual([{ embed: ["repeat"] }]);
    }
  });
});
