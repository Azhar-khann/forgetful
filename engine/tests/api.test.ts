import type { Server } from "node:http";
import type { AddressInfo } from "node:net";
import { eq } from "drizzle-orm";
import { afterAll, beforeAll, beforeEach, describe, expect, test, vi } from "vitest";
import { createApp } from "../src/api/app.ts";
import { connect } from "../src/db/connect.ts";
import { extractions, memUsers, noteEvents, notes, sessions, usage } from "../src/db/schema.ts";
import type { Fact } from "../src/extract/request.ts";
import { createModels } from "../src/models/client.ts";
import { fakeModel } from "../src/models/fake.ts";
import { prepareTestDatabase } from "./testDb.ts";

let connection: ReturnType<typeof connect>;
let server: Server;
let url: string;

beforeAll(async () => {
  connection = connect(await prepareTestDatabase());
  const { db } = connection;
  const app = createApp({ db, models: createModels({ db }) });
  await new Promise<void>((resolve) => {
    server = app.listen(0, "127.0.0.1", () => resolve());
  });
  url = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
}, 60_000);

afterAll(async () => {
  await new Promise((resolve) => server?.close(resolve));
  await connection?.client.end();
});

beforeEach(async () => {
  for (const table of [memUsers, extractions, usage]) await connection.db.delete(table);
  fakeModel.reset();
});

// --- helpers ---

async function call(method: string, path: string, body?: unknown) {
  const response = await fetch(url + path, {
    method,
    headers: { "content-type": "application/json" },
    body: typeof body === "string" ? body : JSON.stringify(body),
  });
  const text = await response.text();
  return { status: response.status, body: text === "" ? undefined : JSON.parse(text) };
}

const A = "q_a__plain";
const B = "q_b__plain";
const createMemory = (id: string) => call("POST", "/users", { id, config: {} });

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
const addFacts = (reply: Fact[]) => fakeModel.addReply(JSON.stringify({ facts: reply }));

async function saveSession(id: string, body: object = session, reply = facts) {
  addFacts(reply);
  const response = await call("POST", `/users/${id}/sessions`, body);
  expect(response.status).toBe(201);
}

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
      found.map(({ id }) => ({
        noteId: id,
        event: "retrieved",
        simTime: "2023-10-09 09:00:00",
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
    ]),
    ["a session before the memory's clock", 409, "POST", SESSIONS,
      { ...session, label: "s08", timestamp: "2023-10-09T06:59:59" }],
    ["a search before the memory's clock", 409, "POST", SEARCH,
      { ...search, time: "2023-10-09T06:59:59" }],
    // Things that exist already, or do not exist.
    ["an id that is taken", 409, "POST", "/users", { id: A, config: {} }],
    ["a label that is taken", 409, "POST", SESSIONS, { ...session, timestamp: "2023-10-10T07:00:00" }],
    ["a session for an unknown memory", 404, "POST", `/users/${B}/sessions`, session],
    ["a search of an unknown memory", 404, "POST", `/users/${B}/search`, search],
    ["deleting an unknown memory", 404, "DELETE", `/users/${B}`],
    // Other bodies that do not fit.
    ["a rule that does not exist yet", 400, "POST", "/users", { id: B, config: { decay: true } }],
    ["a new memory without a config", 400, "POST", "/users", { id: B }],
    ["a new memory with an empty id", 400, "POST", "/users", { id: "", config: {} }],
    ["a session without turns", 400, "POST", SESSIONS, { ...session, label: "s08", turns: [] }],
    ["a message without content", 400, "POST", SESSIONS,
      { ...session, label: "s08", turns: [{ role: "user" }] }],
    ["an empty query", 400, "POST", SEARCH, { ...search, query: "" }],
    ["a limit of 0", 400, "POST", SEARCH, { ...search, limit: 0 }],
    ["a limit that is not a whole number", 400, "POST", SEARCH, { ...search, limit: 1.5 }],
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
