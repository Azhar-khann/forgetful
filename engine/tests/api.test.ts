import { eq } from "drizzle-orm";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { extractions, memUsers, noteEvents, notes, sessions, usage } from "../src/db/schema.ts";
import type { Fact } from "../src/extract/request.ts";
import { fakeModel } from "../src/models/fake.ts";
import { END_OF_DAY_STEPS, type EndOfDayStep } from "../src/rules/clock.ts";
import {
  addFacts,
  ALL,
  BOTH,
  CONSOLIDATE,
  call,
  connection,
  createMemory,
  DECAY,
  REINFORCE,
  saveSession as saveFacts,
  useTestApp,
} from "./testApp.ts";

useTestApp();

// --- helpers ---

const A = "q_a__plain";
const B = "q_b__plain";

const turns = [
  { role: "user", content: "I moved to Dubai. Any advice?" },
  { role: "assistant", content: "Get an Emirates ID first." },
];
const session = { label: "s07", timestamp: "2023-10-09T07:00:00", turns };
const search = { query: "Where do I live?", time: "2023-10-09T09:00:00" };

const facts: Fact[] = [
  { text: "On 2023-10-09 the user said they moved to Dubai.", kind: "user_fact", messages: [1] },
  {
    text: "On 2023-10-09 the assistant recommended getting an Emirates ID first.",
    kind: "assistant_info",
    messages: [1, 2],
  },
];
const saveSession = (id: string, body: object = session, reply = facts) =>
  saveFacts(id, body, reply);

type Status = (typeof notes.$inferSelect)["status"];
const note = (userId: string, text: string, embedding: number[], status: Status = "active") => ({
  userId,
  text,
  kind: "user_fact" as const,
  embedding,
  status,
  createdAt: "2023-10-09T07:00:00",
  lastTouchedAt: "2023-10-09T07:00:00",
  sourceSessions: ["s07"],
});

// Every row in the database, shortened where the details cannot change.
async function everything() {
  const { db } = connection;
  return {
    memUsers: await db.select().from(memUsers).orderBy(memUsers.id),
    sessions: await db.select().from(sessions).orderBy(sessions.id),
    notes: await db.select({ id: notes.id, status: notes.status }).from(notes).orderBy(notes.id),
    noteEvents: await db.select().from(noteEvents).orderBy(noteEvents.id),
    extractions: await db.$count(extractions),
    usage: await db.$count(usage),
  };
}

// --- the normal case of each route ---

describe("POST /users", () => {
  test("creates a memory whose clock has not started", async () => {
    expect(await createMemory(A)).toEqual({ status: 201, body: { id: A } });
    expect(await connection.db.select().from(memUsers)).toEqual([
      { id: A, config: {}, simTime: null },
    ]);
  });

  test.each([
    ["plain", {}],
    ["decay", DECAY],
    ["reinforce", REINFORCE],
    ["decay and reinforcement together", BOTH],
    ["consolidate, at effort none", CONSOLIDATE],
    ["consolidate, at effort low",
      { consolidation: { ...CONSOLIDATE.consolidation, reasoning_effort: "low" as const } }],
    ["all", ALL],
    ["w = 0", { ...DECAY, w: 0 }],
    ["w = 1", { ...DECAY, w: 1 }],
  ])("accepts and saves the config for %s", async (_, config) => {
    expect((await createMemory(A, config)).status).toBe(201);
    expect(await connection.db.select().from(memUsers)).toMatchObject([{ config }]);
  });
});

describe("POST /users/:id/sessions", () => {
  test("saves the session, one note per fact and one event per note", async () => {
    const { db } = connection;
    await createMemory(A);
    addFacts(facts);

    expect(await call("POST", `/users/${A}/sessions`, session)).toEqual({
      status: 201,
      body: { notes_created: 2, messages_with_notes: [1, 2] },
    });

    const time = "2023-10-09 07:00:00";
    expect(await db.select().from(memUsers)).toMatchObject([{ id: A, simTime: time }]);
    expect(await db.select().from(sessions)).toMatchObject([
      { userId: A, sessionLabel: "s07", timestamp: time, turns },
    ]);
    const saved = await db.select().from(notes).orderBy(notes.id);
    expect(saved).toMatchObject(
      facts.map(({ text, kind }, i) => ({
        userId: A,
        text,
        kind,
        strength: 1,
        status: "active",
        createdAt: time,
        lastTouchedAt: time,
        mergedInto: null,
        supersededBy: null,
        sourceSessions: ["s07"],
        sourceMessages: [["s07:1"], ["s07:1", "s07:2"]][i],
      })),
    );
    expect(await db.select().from(noteEvents).orderBy(noteEvents.id)).toMatchObject(
      saved.map(({ id }) => ({
        noteId: id,
        simTime: time,
        event: "created",
        details: { session: "s07" },
      })),
    );
    // One call to extract, and one to embed both facts together.
    expect(await db.select().from(usage).orderBy(usage.id)).toMatchObject([
      { userId: A, phase: "extract" },
      { userId: A, phase: "embed" },
    ]);
    expect(fakeModel.sent[1]).toEqual({ embed: facts.map((fact) => fact.text) });
  });

  test("saves a chat that has no facts, and moves the clock", async () => {
    const { db } = connection;
    await createMemory(A);
    addFacts([]);
    expect(await call("POST", `/users/${A}/sessions`, session)).toEqual({
      status: 201,
      body: { notes_created: 0, messages_with_notes: [] },
    });
    expect(await db.$count(sessions)).toBe(1);
    expect(await db.$count(notes)).toBe(0);
    expect(await db.select().from(memUsers)).toMatchObject([{ simTime: "2023-10-09 07:00:00" }]);
  });

  test("replies with the messages that produced notes, in order and each once", async () => {
    await createMemory(A);
    const long = Array.from({ length: 12 }, (_, i) => ({ role: "user", content: `Message ${i}` }));
    const from = (...messages: number[]): Fact => ({ text: `${messages}`, kind: "other", messages });
    addFacts([from(10, 2), from(9), from(2)]);
    expect(await call("POST", `/users/${A}/sessions`, { ...session, turns: long })).toEqual({
      status: 201,
      body: { notes_created: 3, messages_with_notes: [2, 9, 10] },
    });
  });

  test("refuses a chat whose facts point at a message that does not exist", async () => {
    vi.spyOn(console, "error").mockImplementationOnce(() => {});
    await createMemory(A);
    addFacts([facts[0]!, { ...facts[1]!, messages: [3] }]);
    const { status, body } = await call("POST", `/users/${A}/sessions`, session);
    expect(status).toBe(500);
    expect(body.error).toContain("out of range (the chat has 2 messages)");
    expect(await everything()).toMatchObject({ sessions: [], notes: [], extractions: 0 });
  });

  test("accepts a second session at exactly the same time", async () => {
    await createMemory(A);
    await saveSession(A);
    const empty = { ...session, label: "s08", turns: [{ role: "user", content: "" }] };
    await saveSession(A, empty, [facts[0]!]);
    expect(await connection.db.$count(sessions)).toBe(2);
  });

  test("saves nothing when a model call fails", async () => {
    vi.spyOn(console, "error").mockImplementationOnce(() => {});
    await createMemory(A);
    const before = await everything();
    // No reply is set, so the fake model fails.
    expect((await call("POST", `/users/${A}/sessions`, session)).status).toBe(500);
    expect(await everything()).toEqual(before);
  });

  test("saves neither of the notes when the second call, to embed them, fails", async () => {
    vi.spyOn(console, "error").mockImplementationOnce(() => {});
    vi.spyOn(fakeModel, "embed").mockRejectedValueOnce(new Error("embedding failed"));
    await createMemory(A);
    addFacts(facts);
    expect(await call("POST", `/users/${A}/sessions`, session)).toEqual({
      status: 500,
      body: { error: "embedding failed" },
    });
    expect(await everything()).toMatchObject({
      memUsers: [{ id: A, simTime: null }],
      sessions: [],
      notes: [],
      noteEvents: [],
      extractions: 1, // kept: the next try does not pay for it again
    });
  });

  test("accepts a chat larger than Express's usual 100 KB", async () => {
    await createMemory(A);
    const long = [{ role: "user", content: "x".repeat(300_000) }];
    await saveSession(A, { ...session, turns: long }, []);
  });
});

describe("POST /users/:id/search", () => {
  // A vector whose similarity to `to` falls as `distance` grows.
  async function vectors(texts: string[]) {
    const { vectors } = await fakeModel.embed(texts);
    fakeModel.reset();
    return vectors;
  }
  const away = (to: number[], other: number[], distance: number) =>
    to.map((value, i) => value + distance * other[i]!);

  test("returns a saved note", async () => {
    await createMemory(A);
    await saveSession(A);
    // In fake mode the same text always has the same vector, so this is a perfect match.
    const { status, body } = await call("POST", `/users/${A}/search`, {
      ...search,
      query: facts[1]!.text,
    });
    expect(status).toBe(200);
    expect(body.notes).toHaveLength(2);
    expect(body.notes[0]).toEqual({
      id: expect.any(Number),
      text: facts[1]!.text,
      created_at: "2023-10-09T07:00:00",
      source_sessions: ["s07"],
      source_messages: ["s07:1", "s07:2"],
      similarity: expect.closeTo(1, 5),
      score: body.notes[0].similarity,
    });
  });

  test("returns only active notes of that memory, best first, at most limit", async () => {
    const { db } = connection;
    await createMemory(A);
    await createMemory(B);
    const [query, other] = await vectors([search.query, "something else"]);
    const at = (distance: number) => away(query!, other!, distance);
    await db.insert(notes).values([
      note(A, "third", at(1.5)),
      note(A, "first", at(0.5)),
      note(A, "fourth", at(2)),
      note(A, "second", at(1)),
      // Perfect matches that must not be returned.
      note(A, "faded", at(0), "faded"),
      note(A, "merged", at(0), "merged"),
      note(A, "superseded", at(0), "superseded"),
      note(A, "removed", at(0), "removed"),
      note(B, "of another memory", at(0)),
    ]);

    const { body } = await call("POST", `/users/${A}/search`, { ...search, limit: 3 });

    const found: { id: number; text: string; similarity: number }[] = body.notes;
    expect(found.map(({ text }) => text)).toEqual(["first", "second", "third"]);
    // The two fake vectors are almost at right angles, so each similarity is close to
    // 1 / √(1 + distance²).
    expect(found[0]!.similarity).toBeCloseTo(1 / Math.hypot(1, 0.5), 1);
    expect(found[2]!.similarity).toBeCloseTo(1 / Math.hypot(1, 1.5), 1);

    // A "retrieved" event for each note returned, and for no other.
    expect(await db.select().from(noteEvents).orderBy(noteEvents.id)).toMatchObject(
      found.map(({ id, similarity }, i) => ({
        noteId: id,
        event: "retrieved",
        simTime: "2023-10-09 09:00:00",
        details: { rank: i + 1, similarity, score: similarity },
      })),
    );
    expect(await db.select().from(usage)).toMatchObject([{ userId: A, phase: "search" }]);
  });

  test("returns 30 notes when no limit is given", async () => {
    await createMemory(A);
    const [query] = await vectors([search.query]);
    const many = Array.from({ length: 31 }, (_, i) => note(A, `note ${i}`, query!));
    await connection.db.insert(notes).values(many);
    const { body } = await call("POST", `/users/${A}/search`, search);
    // All equally similar, so they come in the order they were saved.
    expect(body.notes.map(({ text }: { text: string }) => text)).toEqual(
      many.slice(0, 30).map(({ text }) => text),
    );
  });

  test("returns nothing from an empty memory, and does not move its clock", async () => {
    await createMemory(A);
    expect(await call("POST", `/users/${A}/search`, search)).toEqual({
      status: 200,
      body: { notes: [] },
    });
    expect(await connection.db.select().from(memUsers)).toMatchObject([{ simTime: null }]);
  });
});

describe("the end-of-day steps", () => {
  // Records each day that ended.
  let ends: string[];
  const record: EndOfDayStep = async (_services, memory, { day, midnight }) => {
    ends.push(`${memory.id} ${day} ${midnight}`);
    return { faded: 2 };
  };
  beforeEach(() => {
    ends = [];
    END_OF_DAY_STEPS.push(record);
  });
  afterEach(() => {
    END_OF_DAY_STEPS.splice(END_OF_DAY_STEPS.indexOf(record), 1);
  });

  const endOfDay = (time: string, id = A) => call("POST", `/users/${id}/end-of-day`, { time });
  const at = (label: string, timestamp: string) => ({ ...session, label, timestamp });

  test("run 7 times for a chat a week after the last, each as of that day's midnight", async () => {
    await createMemory(A);
    await saveSession(A, at("s01", "2023-02-25T18:00:00"));
    expect(ends).toEqual([]); // the first chat only sets the clock
    await saveSession(A, at("s02", "2023-03-04T09:00:00"));
    expect(ends).toEqual([
      `${A} 2023-02-25 2023-02-26T00:00:00`,
      `${A} 2023-02-26 2023-02-27T00:00:00`,
      `${A} 2023-02-27 2023-02-28T00:00:00`,
      `${A} 2023-02-28 2023-03-01T00:00:00`,
      `${A} 2023-03-01 2023-03-02T00:00:00`,
      `${A} 2023-03-02 2023-03-03T00:00:00`,
      `${A} 2023-03-03 2023-03-04T00:00:00`,
    ]);
  });

  test("do not run for a chat later the same day", async () => {
    await createMemory(A);
    await saveSession(A, at("s01", "2023-02-25T00:00:00"));
    await saveSession(A, at("s02", "2023-02-25T23:59:59"));
    expect(ends).toEqual([]);
  });

  test("run before the chat's own model calls and notes", async () => {
    await createMemory(A);
    await saveSession(A, at("s01", "2023-02-25T18:00:00"));
    fakeModel.reset();
    const seen: [notes: number, calls: number][] = [];
    const count: EndOfDayStep = async ({ db }) => {
      seen.push([(await db.select().from(notes)).length, fakeModel.sent.length]);
      return { faded: 0 };
    };
    END_OF_DAY_STEPS.push(count);
    try {
      await saveSession(A, at("s02", "2023-02-26T18:00:00"));
    } finally {
      END_OF_DAY_STEPS.pop();
    }
    expect(seen).toEqual([[facts.length, 0]]);
  });

  test("run up to the time given to POST end-of-day, which moves the clock to it", async () => {
    await createMemory(A);
    await saveSession(A, at("s01", "2023-12-30T18:00:00"));

    expect(await endOfDay("2023-12-30T20:00:00")).toEqual({
      status: 200,
      body: { days_ended: 0, faded: 0 },
    });
    // Midnight is when a day has ended, so the second call runs nothing again.
    expect((await endOfDay("2024-01-01T00:00:00")).body).toEqual({ days_ended: 2, faded: 4 });
    expect((await endOfDay("2024-01-01T00:00:00")).body).toEqual({ days_ended: 0, faded: 0 });
    expect((await endOfDay("2024-01-02T09:30:00")).body).toEqual({ days_ended: 1, faded: 2 });

    expect(ends).toEqual([
      `${A} 2023-12-30 2023-12-31T00:00:00`,
      `${A} 2023-12-31 2024-01-01T00:00:00`,
      `${A} 2024-01-01 2024-01-02T00:00:00`,
    ]);
    expect(await connection.db.select().from(memUsers)).toMatchObject([
      { simTime: "2024-01-02 09:30:00" },
    ]);
  });

  test("do not run in a memory with no clock yet, whose clock is only set", async () => {
    await createMemory(A);
    expect((await endOfDay("2023-12-30T20:00:00")).body).toEqual({ days_ended: 0, faded: 0 });
    expect(ends).toEqual([]);
    expect(await connection.db.select().from(memUsers)).toMatchObject([
      { simTime: "2023-12-30 20:00:00" },
    ]);
  });

  test("that fail leave the clock at the last day done, so the rest can run again", async () => {
    vi.spyOn(console, "error").mockImplementationOnce(() => {});
    await createMemory(A);
    await saveSession(A); // 2023-10-09T07:00:00
    const before = await everything();
    // Fails at the end of 11 October, after changing something in its own transaction.
    const breaks: EndOfDayStep = async ({ db }, _memory, { day }) => {
      if (day !== "2023-10-11") return { faded: 0 };
      return db.transaction(async (tx) => {
        await tx.update(notes).set({ status: "faded" });
        throw new Error("the step failed");
      });
    };
    END_OF_DAY_STEPS.push(breaks);
    try {
      expect((await endOfDay("2023-10-12T09:00:00")).status).toBe(500);
    } finally {
      END_OF_DAY_STEPS.pop();
    }
    expect(await everything()).toEqual({
      ...before,
      memUsers: [{ ...before.memUsers[0]!, simTime: "2023-10-11 00:00:00" }],
    });

    ends = [];
    expect((await endOfDay("2023-10-12T09:00:00")).body).toEqual({ days_ended: 1, faded: 2 });
    expect(ends).toEqual([`${A} 2023-10-11 2023-10-12T00:00:00`]);
  });
});

describe("GET /users/:id/notes/:noteId/history", () => {
  test("returns the note, and its events in order of simulated time, then id", async () => {
    const { db } = connection;
    await createMemory(A);
    await saveSession(A);
    const [first] = await db.select().from(notes).orderBy(notes.id);
    // Saved out of order, two of them at the same time.
    await db.insert(noteEvents).values(
      [
        ["2023-12-01T00:00:00", "faded"],
        ["2023-11-01T08:00:00", "reinforced"],
        ["2023-11-01T08:00:00", "retrieved"],
      ].map(([simTime, event]) => ({ noteId: first!.id, simTime: simTime!, event: event as "faded" })),
    );

    const { status, body } = await call("GET", `/users/${A}/notes/${first!.id}/history`);

    expect(status).toBe(200);
    expect(body.note).toEqual({
      id: first!.id,
      text: facts[0]!.text,
      kind: "user_fact",
      status: "active",
      strength: 1,
      created_at: "2023-10-09T07:00:00",
      last_touched_at: "2023-10-09T07:00:00",
      source_sessions: ["s07"],
      source_messages: ["s07:1"],
    });
    const event = (sim_time: string, event: string, details = {}) => ({
      id: expect.any(Number),
      sim_time,
      event,
      details,
    });
    expect(body.events).toEqual([
      event("2023-10-09T07:00:00", "created", { session: "s07" }),
      event("2023-11-01T08:00:00", "reinforced"),
      event("2023-11-01T08:00:00", "retrieved"),
      event("2023-12-01T00:00:00", "faded"),
    ]);
  });

  test("shows a search as a retrieved event", async () => {
    await createMemory(A);
    await saveSession(A);
    const { body } = await call("POST", `/users/${A}/search`, search);
    const [best] = body.notes;
    const history = await call("GET", `/users/${A}/notes/${best.id}/history`);
    expect(history.body.events).toMatchObject([
      { event: "created" },
      {
        event: "retrieved",
        sim_time: search.time,
        details: { rank: 1, similarity: best.similarity, score: best.score },
      },
    ]);
  });

  test("refuses a note of another memory, and one that does not exist", async () => {
    await createMemory(A);
    await createMemory(B);
    await saveSession(A);
    const [own] = await connection.db.select().from(notes);
    const history = (memory: string, id: unknown) =>
      call("GET", `/users/${memory}/notes/${id}/history`);

    expect((await history(A, own!.id)).status).toBe(200);
    for (const [memory, id] of [
      [B, own!.id],
      ["q_c__plain", own!.id],
      [A, own!.id + 1000],
      [A, 99_999_999_999],
      [A, "x"],
      [A, `${own!.id}x`],
    ] as const) {
      expect(await history(memory, id)).toEqual({
        status: 404,
        body: { error: expect.any(String) },
      });
    }
  });
});

describe("GET /users/:id/stats", () => {
  test("of a new memory", async () => {
    await createMemory(A);
    expect(await call("GET", `/users/${A}/stats`)).toEqual({
      status: 200,
      body: {
        clock: null,
        notes: { active: 0, faded: 0, merged: 0, superseded: 0, removed: 0, total: 0 },
        active_messages: {},
        reinforcement: {
          search: { touches: 0, strength_added: 0, similarity_bands: {} },
          repeat: { touches: 0, strength_added: 0 },
        },
        consolidation: {
          SAME: { received: 0, applied: 0, skipped: 0, skipped_because: {}, applied_similarities: [] },
          UPDATES: { received: 0, applied: 0, skipped: 0, skipped_because: {}, applied_similarities: [] },
          REMOVES: { received: 0, applied: 0, skipped: 0, skipped_because: {}, applied_similarities: [] },
        },
        usage: {},
      },
    });
  });

  test("counts the memory's own notes, touches and model calls", async () => {
    const { db } = connection;
    await createMemory(A);
    await createMemory(B);
    const [vector] = (await fakeModel.embed(["x"])).vectors;
    const from = (userId: string, status: Status, ...sourceMessages: string[]) => ({
      ...note(userId, "text", vector!, status),
      sourceMessages,
    });
    const saved = await db
      .insert(notes)
      .values([
        from(A, "active", "s10:11", "s10:2"),
        from(A, "active", "s10:9"),
        from(A, "active", "s10:2"),
        from(A, "active", "s02:1"),
        from(A, "active", "s100:4"),
        from(A, "faded", "s02:3"),
        from(A, "faded", "s03:1"),
        from(A, "removed", "s04:1"),
        from(B, "active", "s05:1"),
      ])
      .returning({ id: notes.id });

    const touch = (index: number, by: string, similarity: number, before: number, after: number) => ({
      noteId: saved[index]!.id,
      simTime: "2023-10-09T07:00:00",
      event: "reinforced" as const,
      details: { by, similarity, before, after },
    });
    await db.insert(noteEvents).values([
      touch(0, "search", 0.3, 1, 1.1), // 0.3 is in the band that starts at 0.3
      touch(0, "search", 0.39, 1.1, 1.2),
      touch(1, "search", 0.4, 1, 1.1),
      touch(2, "search", 1, 1.95, 2), // exactly 1 counts in the last band
      touch(2, "search", -0.05, 1, 1.1),
      touch(3, "repeat", 0.9, 1, 1.5),
      touch(6, "repeat", 0.86, 1, 1.5), // faded later, but the touch still counts
      touch(8, "search", 0.3, 1, 1.1), // another memory's
      touch(8, "repeat", 0.9, 1, 1.5),
    ]);

    const spent = (userId: string | null, phase: string, costUsd: number) => ({
      userId,
      phase,
      model: "fake",
      inputTokens: 100,
      outputTokens: 10,
      reasoningTokens: 5,
      costUsd,
      durationMs: 1,
    });
    await db.insert(usage).values([
      spent(A, "extract", 0.001),
      spent(A, "extract", 0.002),
      spent(A, "embed", 0.0005),
      spent(B, "extract", 1),
      spent(null, "extract", 1),
    ]);
    await call("POST", `/users/${A}/end-of-day`, { time: "2023-10-09T07:00:00" });

    const { body } = await call("GET", `/users/${A}/stats`);

    expect(body).toEqual({
      clock: "2023-10-09T07:00:00",
      notes: { active: 5, faded: 2, merged: 0, superseded: 0, removed: 1, total: 8 },
      active_messages: { s02: [1], s10: [2, 9, 11], s100: [4] },
      reinforcement: {
        search: {
          touches: 5,
          strength_added: expect.closeTo(0.45, 10),
          similarity_bands: { "-0.1": 1, "0.3": 2, "0.4": 1, "0.9": 1 },
        },
        repeat: { touches: 2, strength_added: 1 },
      },
      consolidation: {
        SAME: { received: 0, applied: 0, skipped: 0, skipped_because: {}, applied_similarities: [] },
        UPDATES: { received: 0, applied: 0, skipped: 0, skipped_because: {}, applied_similarities: [] },
        REMOVES: { received: 0, applied: 0, skipped: 0, skipped_because: {}, applied_similarities: [] },
      },
      usage: {
        embed: { calls: 1, input_tokens: 100, output_tokens: 10, cost_usd: 0.0005 },
        extract: { calls: 2, input_tokens: 200, output_tokens: 20, cost_usd: 0.003 },
      },
    });
    expect(Object.keys(body.active_messages)).toEqual(["s02", "s10", "s100"]);
  });
});

describe("DELETE /users/:id", () => {
  test("removes the memory's rows but leaves extractions, usage and other memories", async () => {
    const { db } = connection;
    await createMemory(A);
    await createMemory(B);
    await saveSession(A);
    await call("POST", `/users/${B}/sessions`, session); // the same chat: its facts are cached
    await call("POST", `/users/${A}/search`, search);
    const before = await everything();
    expect(before).toMatchObject({ extractions: 1, usage: 4 });
    expect(before.noteEvents).toHaveLength(6);

    expect(await call("DELETE", `/users/${A}`)).toEqual({ status: 204, body: undefined });

    const after = await everything();
    expect(after.memUsers.map(({ id }) => id)).toEqual([B]);
    expect(after.sessions.map(({ userId }) => userId)).toEqual([B]);
    expect(await db.select({ userId: notes.userId }).from(notes)).toEqual([
      { userId: B },
      { userId: B },
    ]);
    expect(after.noteEvents).toHaveLength(2);
    expect(after.extractions).toBe(before.extractions);
    expect(after.usage).toBe(before.usage);
    expect(await db.$count(usage, eq(usage.userId, A))).toBe(3);
  });
});

// --- refusals ---

describe("refused, with nothing written and no model called", () => {
  const SESSIONS = `/users/${A}/sessions`;
  const SEARCH = `/users/${A}/search`;
  const END_OF_DAY = `/users/${A}/end-of-day`;
  const message = turns[0]!;
  const badTimes = [
    "2023-10-09T07:00:00Z",
    "2023-10-09T07:00:00+05:00",
    "2023-10-09 07:00:00",
    "2023-10-09T07:00",
    "2023-10-09T07:00:00.000",
    "2023-10-09",
    "2023/10/09 (Mon) 07:00",
    "2023-02-30T07:00:00",
    "2023-10-09T25:00:00",
    "",
  ];

  const { w: _, ...decayWithoutW } = DECAY;
  const { w: __, ...reinforceWithoutW } = REINFORCE;
  const badConfigs: [name: string, config: unknown][] = [
    ["decay but no w", decayWithoutW],
    ["reinforcement but no w", reinforceWithoutW],
    ["w but no rule", { w: 0.5 }],
    ["w = 0 but no rule", { w: 0 }],
    ["w below 0", { ...DECAY, w: -0.1 }],
    ["w above 1", { ...DECAY, w: 1.1 }],
    ["w as text", { ...DECAY, w: "0.5" }],
    ["decay: true", { w: 0.5, decay: true }],
    ["an empty decay block", { w: 0.5, decay: {} }],
    // Each setting in turn left out.
    ...Object.keys(DECAY.decay).map((name): [string, unknown] => [
      `no ${name}`,
      { w: 0.5, decay: { ...DECAY.decay, [name]: undefined } },
    ]),
    ...Object.keys(REINFORCE.reinforcement).map((name): [string, unknown] => [
      `no ${name}`,
      { w: 0.5, reinforcement: { ...REINFORCE.reinforcement, [name]: undefined } },
    ]),
    ["an unknown field", { ...DECAY, half_life_days: 21 }],
    ["an unknown field in a block", { w: 0.5, decay: { ...DECAY.decay, half_life: 21 } }],
    ["an empty consolidation block", { ...BOTH, consolidation: {} }],
    ["a half-life of 0", { w: 0.5, decay: { ...DECAY.decay, half_life_days: 0 } }],
    ["half a note to touch",
      { w: 0.5, reinforcement: { ...REINFORCE.reinforcement, search_top: 2.5 } }],
  ];

  const { consolidation: settings } = CONSOLIDATE;
  const badConsolidation: [name: string, config: unknown][] = [
    ["w and consolidation only", { ...CONSOLIDATE, w: 0.5 }],
    ...Object.keys(settings).map((name): [string, unknown] => [
      `no ${name}`,
      { consolidation: { ...settings, [name]: undefined } },
    ]),
    ["effort medium", { consolidation: { ...settings, reasoning_effort: "medium" } }],
    ["11 candidates", { consolidation: { ...settings, candidates_max: 11 } }],
    ["a threshold above 1", { consolidation: { ...settings, candidate_threshold: 1.2 } }],
    ["another field in consolidation", { consolidation: { ...settings, merge: true } }],
    ["all without w", { ...ALL, w: undefined }],
  ];

  // The memory exists, its clock is at 2023-10-09T07:00:00, and it has session s07.
  const cases: [name: string, status: number, method: string, path: string, body?: unknown][] = [
    // The fairness rule (spec section 6).
    ["a message with has_answer", 400, "POST", SESSIONS,
      { ...session, label: "s08", turns: [{ ...message, has_answer: true }] }],
    ["a message with any other field", 400, "POST", SESSIONS,
      { ...session, label: "s08", turns: [message, { ...message, name: "x" }] }],
    ["a system message", 400, "POST", SESSIONS,
      { ...session, label: "s08", turns: [{ role: "system", content: "x" }] }],
    ...["answer_da72b1b4_1", "ultrachat_279487", "s", "7", "S08", "s08_1", " s08", "s08\n"].map(
      (label): (typeof cases)[number] =>
        [`the label ${JSON.stringify(label)}`, 400, "POST", SESSIONS, { ...session, label }],
    ),
    ...["question_type", "answer", "answer_session_ids", "haystack_session_ids"].flatMap(
      (field): typeof cases => [
        [`${field} on a session`, 400, "POST", SESSIONS, { ...session, label: "s08", [field]: "x" }],
        [`${field} on a search`, 400, "POST", SEARCH, { ...search, [field]: "x" }],
        [`${field} on a new memory`, 400, "POST", "/users", { id: B, config: {}, [field]: "x" }],
        [`${field} in a config`, 400, "POST", "/users", { id: B, config: { [field]: "x" } }],
      ],
    ),
    // Times.
    ...badTimes.flatMap((time): typeof cases => [
      [`a session at "${time}"`, 400, "POST", SESSIONS, { ...session, label: "s08", timestamp: time }],
      [`a search at "${time}"`, 400, "POST", SEARCH, { ...search, time }],
      [`an end of day at "${time}"`, 400, "POST", END_OF_DAY, { time }],
    ]),
    ["a session before the memory's clock", 409, "POST", SESSIONS,
      { ...session, label: "s08", timestamp: "2023-10-09T06:59:59" }],
    ["a search before the memory's clock", 409, "POST", SEARCH,
      { ...search, time: "2023-10-09T06:59:59" }],
    ["an end of day before the memory's clock", 409, "POST", END_OF_DAY,
      { time: "2023-10-09T06:59:59" }],
    // Things that exist already, or do not exist.
    ["an id that is taken", 409, "POST", "/users", { id: A, config: {} }],
    ["a label that is taken", 409, "POST", SESSIONS, { ...session, timestamp: "2023-10-10T07:00:00" }],
    ["a session for an unknown memory", 404, "POST", `/users/${B}/sessions`, session],
    ["a search of an unknown memory", 404, "POST", `/users/${B}/search`, search],
    ["an end of day in an unknown memory", 404, "POST", `/users/${B}/end-of-day`,
      { time: search.time }],
    ["the stats of an unknown memory", 404, "GET", `/users/${B}/stats`],
    ["deleting an unknown memory", 404, "DELETE", `/users/${B}`],
    // Configs (spec section 10).
    ...badConsolidation.map(([name, config]): (typeof cases)[number] =>
      [`a config with ${name}`, 400, "POST", "/users", { id: B, config }]),
    ...badConfigs.map(([name, config]): (typeof cases)[number] =>
      [`a config with ${name}`, 400, "POST", "/users", { id: B, config }]),
    // Other bodies that do not fit.
    ["a new memory without a config", 400, "POST", "/users", { id: B }],
    ["a new memory with an empty id", 400, "POST", "/users", { id: "", config: {} }],
    ["a session without turns", 400, "POST", SESSIONS, { ...session, label: "s08", turns: [] }],
    ["a message without content", 400, "POST", SESSIONS,
      { ...session, label: "s08", turns: [{ role: "user" }] }],
    ["an empty query", 400, "POST", SEARCH, { ...search, query: "" }],
    ["a limit of 0", 400, "POST", SEARCH, { ...search, limit: 0 }],
    ["a limit that is not a whole number", 400, "POST", SEARCH, { ...search, limit: 1.5 }],
    ["another field on an end of day", 400, "POST", END_OF_DAY, { time: search.time, limit: 1 }],
    ["an end of day without a time", 400, "POST", END_OF_DAY, {}],
    ["no body", 400, "POST", SEARCH],
    ["broken JSON", 400, "POST", SEARCH, '{"query": '],
    ["a body over 1 MB", 413, "POST", SESSIONS,
      { ...session, label: "s08", turns: [{ role: "user", content: "x".repeat(1_100_000) }] }],
  ];

  test.each(cases)("%s → %i", async (_, status, method, path, body) => {
    await createMemory(A);
    await saveSession(A);
    const before = await everything();
    fakeModel.reset();

    const response = await call(method, path, body);

    expect(response).toEqual({ status, body: { error: expect.any(String) } });
    expect(await everything()).toEqual(before);
    expect(fakeModel.sent).toEqual([]);
  });

  test("the earlier of two sessions saved at once, if the later one is saved first", async () => {
    await createMemory(A);
    const { embed } = fakeModel;
    // While the earlier session waits for its embeddings, the later one is saved.
    vi.spyOn(fakeModel, "embed").mockImplementationOnce(async (texts) => {
      const later = { ...session, label: "s08", timestamp: "2023-10-09T08:00:00" };
      await saveSession(A, later);
      return embed.call(fakeModel, texts);
    });
    addFacts(facts);
    expect((await call("POST", `/users/${A}/sessions`, session)).status).toBe(409);
    expect(await connection.db.select().from(sessions)).toMatchObject([{ sessionLabel: "s08" }]);
    expect(await connection.db.select().from(memUsers)).toMatchObject([
      { simTime: "2023-10-09 08:00:00" },
    ]);
  });
});
