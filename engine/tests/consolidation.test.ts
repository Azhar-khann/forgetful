// Applying consolidation's labels at the end of each day (spec section 8.3, steps 3 and 4,
// and "When it runs"), with the fake model.
import { and, eq, ne } from "drizzle-orm";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { memUsers, noteEvents, notes } from "../src/db/schema.ts";
import { fakeModel } from "../src/models/fake.ts";
import { EMBEDDING_SIZE } from "../src/models/types.ts";
import type { MemoryConfig } from "../src/rules/config.ts";
import {
  ALL,
  CONSOLIDATE,
  call,
  connection,
  createMemory,
  quoted,
  saveSession,
  useTestApp,
} from "./testApp.ts";

useTestApp();

const C = "q_c__consolidate";
const D = "q_d__consolidate";
const EARLIER = "2023-02-20T10:00:00"; // a day that never ends in these tests
const START = "2023-03-01T08:00:00"; // the clock, before the new notes
const NEW = "2023-03-01T09:00:00"; // the new notes' time
const MIDNIGHT = "2023-03-02T00:00:00"; // when their day ends

// Every note gets an axis of its own besides the ones it shares, so two notes are only as
// similar as their shared axes make them.
let spare: number;
beforeEach(() => {
  spare = 100;
});
function vector(shared: Record<number, number>): number[] {
  const values: number[] = Array(EMBEDDING_SIZE).fill(0);
  let used = 0;
  for (const [axis, value] of Object.entries(shared)) {
    values[Number(axis)] = value;
    used += value ** 2;
  }
  values[spare++] = Math.sqrt(Math.max(0, 1 - used));
  return values;
}

// Each note's text starts with these words, so the fake answers can quote 4 words of any note.
const OPENING = "A test note says";

async function addNote(
  text: string,
  createdAt: string,
  shared: Record<number, number>,
  values: Partial<typeof notes.$inferInsert> = {},
): Promise<number> {
  const [saved] = await connection.db
    .insert(notes)
    .values({
      userId: C,
      text: `${OPENING} ${text}`,
      kind: "user_fact",
      embedding: vector(shared),
      createdAt,
      lastTouchedAt: createdAt,
      sourceSessions: [text],
      sourceMessages: [`${text}:1`],
      ...values,
    })
    .returning({ id: notes.id });
  return saved!.id;
}

// A memory whose clock is at START.
async function memory(config: MemoryConfig = CONSOLIDATE, id = C) {
  expect((await createMemory(id, config)).status).toBe(201);
  expect(await endOfDay(START, id)).toEqual({ days_ended: 0, faded: 0 });
}

async function endOfDay(time: string, id = C) {
  const { status, body } = await call("POST", `/users/${id}/end-of-day`, { time });
  expect(status).toBe(200);
  return body;
}

// Sets the next labelling answer. Each pair is [new note, candidate, relation], by the
// numbers the notes have in the call: in the order they were saved. Each quotes the whole text
// of its two notes, unless quotes are given.
function answer(...pairs: ([number, number, string] | [number, number, string, Quotes])[]) {
  const relations = pairs.map(([newNote, candidate, relation, quotes]) => ({
    new: newNote,
    candidate,
    relation,
    reason: `${relation} because.`,
    ...(quotes && { new_quote: quotes[0], candidate_quote: quotes[1] }),
  }));
  fakeModel.addReply(quoted({ relations }));
}
type Quotes = [newQuote: string, candidateQuote: string];

const note = async (id: number) =>
  (await connection.db.select().from(notes).where(eq(notes.id, id)))[0]!;

const eventsOf = async (id: number) =>
  (
    await connection.db
      .select({ simTime: noteEvents.simTime, event: noteEvents.event, details: noteEvents.details })
      .from(noteEvents)
      .where(and(eq(noteEvents.noteId, id), ne(noteEvents.event, "created")))
      .orderBy(noteEvents.id)
  );

const consolidateCalls = () =>
  fakeModel.sent.filter((sent) => {
    const format = "chat" in sent ? sent.chat.response_format : undefined;
    return format?.type === "json_schema" && format.json_schema.name === "relations";
  });

async function stats(id = C) {
  return (await call("GET", `/users/${id}/stats`)).body;
}

// Everything in the database that consolidation could change.
async function snapshot() {
  const { db } = connection;
  return {
    notes: await db.select().from(notes).orderBy(notes.id),
    events: await db.select().from(noteEvents).orderBy(noteEvents.id),
    memory: await db.select().from(memUsers).orderBy(memUsers.id),
  };
}

const midnight = MIDNIGHT.replace("T", " ");

// A relation's counts in the stats when it got no label.
const NO_LABELS = {
  received: 0,
  dropped: 0,
  applied: 0,
  skipped: 0,
  skipped_because: {},
  applied_similarities: [],
};

describe("the quote check", () => {
  test("drops and counts a pair whose quote is from another note, and leaves both notes", async () => {
    await memory();
    // In the call: 1 Lahore, 2 bike, 3 Dubai, 4 sold.
    const lahore = await addNote("lives in Lahore", EARLIER, { 1: 1 });
    const bike = await addNote("has a bike", EARLIER, { 2: 1 });
    const dubai = await addNote("moved to Dubai", NEW, { 1: 0.9 });
    const sold = await addNote("sold the bike", NEW, { 2: 0.8 });
    // Dubai's UPDATES of Lahore names the right numbers, but quotes the bike as the new note.
    answer(
      [3, 1, "UPDATES", ["A test note says sold the bike", "A test note says lives in Lahore"]],
      [4, 2, "REMOVES"],
    );
    expect(await endOfDay(MIDNIGHT)).toEqual({ days_ended: 1, faded: 0 });

    // The dropped pair leaves both its notes active, and logs nothing.
    expect(await note(lahore)).toMatchObject({ status: "active", supersededBy: null });
    expect(await note(dubai)).toMatchObject({ status: "active" });
    expect(await eventsOf(lahore)).toEqual([]);
    expect((await note(dubai)).labels).toEqual([
      {
        candidate: lahore,
        relation: "UPDATES",
        reason: "UPDATES because.",
        similarity: expect.closeTo(0.9, 6),
        quotes: { new: "A test note says sold the bike", candidate: "A test note says lives in Lahore" },
        outcome: "dropped by the quote check",
        quote_problem: `the new note's quote is not in note ${dubai}`,
      },
    ]);
    // The rest of the answer is applied.
    expect(await note(bike)).toMatchObject({ status: "removed", supersededBy: sold });

    const counts = (await stats()).consolidation;
    expect(counts.UPDATES).toEqual({ ...NO_LABELS, received: 1, dropped: 1 });
    expect(counts.REMOVES).toMatchObject({ received: 1, dropped: 0, applied: 1, skipped: 0 });

    // It is not asked for again: the note was labelled.
    expect(consolidateCalls()).toHaveLength(1);
    await endOfDay("2023-03-02T10:00:00");
    expect(consolidateCalls()).toHaveLength(1);
  });

  test("drops a pair whose quote is in two notes of the call", async () => {
    await memory();
    const old = await addNote("lives in Lahore", EARLIER, { 1: 1 });
    const newer = await addNote("lives in Lahore now", NEW, { 1: 0.9 });
    // "A test note says lives in Lahore" is in both notes.
    answer([2, 1, "SAME", ["A test note says lives in Lahore", "A test note says lives in Lahore"]]);
    await endOfDay(MIDNIGHT);
    expect(await note(newer)).toMatchObject({ status: "active" });
    expect((await note(newer)).labels).toMatchObject([
      { candidate: old, quote_problem: `the new note's quote is also in note ${old}` },
    ]);
    expect((await stats()).consolidation.SAME).toMatchObject({ received: 1, dropped: 1 });
  });
});

describe("the hidden notes in the stats", () => {
  test("list each hidden note with the note that hid it", async () => {
    await memory();
    const lahore = await addNote("lives in Lahore", EARLIER, { 1: 1 });
    const bike = await addNote("has a bike", EARLIER, { 2: 1 });
    const peanuts = await addNote("allergic to peanuts", EARLIER, { 3: 1 });
    const dubai = await addNote("moved to Dubai", NEW, { 1: 0.9 });
    const sold = await addNote("sold the bike", NEW, { 2: 0.8 });
    const allergy = await addNote("can't eat peanuts", NEW, { 3: 0.7 });
    answer([4, 1, "UPDATES"], [5, 2, "REMOVES"], [6, 3, "SAME"]);
    await endOfDay(MIDNIGHT);

    expect((await stats()).hidden_notes).toEqual([
      {
        id: lahore,
        status: "superseded",
        source_messages: ["lives in Lahore:1"],
        hidden_by: { id: dubai, status: "active", source_messages: ["moved to Dubai:1"] },
      },
      {
        id: bike,
        status: "removed",
        source_messages: ["has a bike:1"],
        hidden_by: { id: sold, status: "active", source_messages: ["sold the bike:1"] },
      },
      {
        // A merged note keeps its messages, and the note it was merged into holds them too.
        id: allergy,
        status: "merged",
        source_messages: ["can't eat peanuts:1"],
        hidden_by: {
          id: peanuts,
          status: "active",
          source_messages: ["allergic to peanuts:1", "can't eat peanuts:1"],
        },
      },
    ]);
  });

  test("are none in a memory where nothing was hidden", async () => {
    await memory({});
    await addNote("lives in Lahore", EARLIER, { 1: 1 });
    expect((await stats()).hidden_notes).toEqual([]);
  });
});

describe("each relation", () => {
  test("is applied to the right note, and logged on both", async () => {
    await memory();
    // In the call: 1 Lahore, 2 bike, 3 peanuts, 4 Dubai, 5 sold, 6 allergy.
    const lahore = await addNote("lives in Lahore", EARLIER, { 1: 1 });
    const bike = await addNote("has a bike", EARLIER, { 2: 1 });
    const peanuts = await addNote("allergic to peanuts", EARLIER, { 3: 1 }, { strength: 1.6 });
    const dubai = await addNote("moved to Dubai", NEW, { 1: 0.9 });
    const sold = await addNote("sold the bike", NEW, { 2: 0.8 });
    const allergy = await addNote("can't eat peanuts", NEW, { 3: 0.7 });
    answer([4, 1, "UPDATES"], [5, 2, "REMOVES"], [6, 3, "SAME"]);

    expect(await endOfDay(MIDNIGHT)).toEqual({ days_ended: 1, faded: 0 });

    // UPDATES: the older note is superseded by the new one, which stays.
    expect(await note(lahore)).toMatchObject({ status: "superseded", supersededBy: dubai });
    expect(await note(dubai)).toMatchObject({ status: "active", supersededBy: null });
    expect(await eventsOf(lahore)).toEqual([
      {
        simTime: midnight,
        event: "superseded",
        details: {
          other_note: dubai,
          relation: "UPDATES",
          reason: "UPDATES because.",
          similarity: expect.closeTo(0.9, 6),
        },
      },
    ]);

    // REMOVES: the older note is removed. The new one stays active: it says what ended.
    expect(await note(bike)).toMatchObject({ status: "removed", supersededBy: sold });
    expect(await note(sold)).toMatchObject({ status: "active" });
    expect(await eventsOf(bike)).toMatchObject([
      { event: "removed", details: { other_note: sold, relation: "REMOVES" } },
    ]);

    // SAME: the new note is merged into the older one, which takes over its sources and
    // keeps the larger strength and the later last touch.
    expect(await note(allergy)).toMatchObject({ status: "merged", mergedInto: peanuts });
    expect(await note(peanuts)).toMatchObject({
      status: "active",
      text: `${OPENING} allergic to peanuts`,
      strength: 1.6,
      lastTouchedAt: NEW.replace("T", " "),
      sourceSessions: ["allergic to peanuts", "can't eat peanuts"],
      sourceMessages: ["allergic to peanuts:1", "can't eat peanuts:1"],
    });
    expect(await eventsOf(allergy)).toEqual([
      {
        simTime: midnight,
        event: "merged",
        details: {
          other_note: peanuts,
          relation: "SAME",
          reason: "SAME because.",
          similarity: expect.closeTo(0.7, 6),
        },
      },
    ]);
    expect(await eventsOf(peanuts)).toEqual([
      {
        simTime: midnight,
        event: "merged",
        details: { merged_note: allergy, before: 1.6, after: 1.6 },
      },
    ]);

    // One call, at the config's effort.
    expect(consolidateCalls()).toMatchObject([{ chat: { reasoning_effort: "none" } }]);
  });

  test("records on each new note the labels it got, and nothing on the older notes", async () => {
    await memory();
    const old = await addNote("old", EARLIER, { 1: 1 });
    const first = await addNote("first", NEW, { 1: 0.9 });
    const second = await addNote("second", NEW, { 2: 1 }); // no candidates
    answer([2, 1, "UPDATES"]);
    await endOfDay(MIDNIGHT);
    expect((await note(first)).labels).toEqual([
      {
        candidate: old,
        relation: "UPDATES",
        reason: "UPDATES because.",
        similarity: expect.closeTo(0.9, 6),
        quotes: { new: "A test note says first", candidate: "A test note says old" },
        outcome: "applied",
      },
    ]);
    expect((await note(second)).labels).toEqual([]);
    expect((await note(old)).labels).toBeNull();
  });

  test("leaves strength as it was when nothing in the merge was stronger", async () => {
    await memory();
    const kept = await addNote("kept", EARLIER, { 1: 1 }, { strength: 0.9 });
    const merged = await addNote("merged", NEW, { 1: 0.95 });
    answer([2, 1, "SAME"]);
    await endOfDay(MIDNIGHT);
    // The larger of 0.9 and 1, not their sum.
    expect(await note(kept)).toMatchObject({ strength: 1 });
    expect(await eventsOf(kept)).toMatchObject([
      { details: { merged_note: merged, before: 0.9, after: 1 } },
    ]);
  });

  test("with decay on, counts both strengths as of the later last touch", async () => {
    await memory(ALL);
    // Touched 21 days before the new note was made, so worth half its 1.6 by then.
    const kept = await addNote("kept", "2023-02-08T09:00:00", { 1: 1 }, { strength: 1.6 });
    const merged = await addNote("merged", NEW, { 1: 0.95 });
    answer([2, 1, "SAME"]);
    await endOfDay(MIDNIGHT);
    expect(await note(kept)).toMatchObject({ lastTouchedAt: NEW.replace("T", " ") });
    expect((await note(kept)).strength).toBeCloseTo(1, 12);
    expect(await eventsOf(kept)).toMatchObject([
      { details: { merged_note: merged, before: expect.closeTo(0.8, 12), after: 1 } },
    ]);
  });
});

describe("several labels on one note", () => {
  test("a note SAME as two older notes is merged into the more similar one", async () => {
    await memory();
    const less = await addNote("less similar", EARLIER, { 1: 1 });
    const more = await addNote("more similar", EARLIER, { 2: 1 });
    const newer = await addNote("newer", NEW, { 1: 0.65, 2: 0.7 });
    answer([3, 1, "SAME"], [3, 2, "SAME"]);
    await endOfDay(MIDNIGHT);
    expect(await note(newer)).toMatchObject({ status: "merged", mergedInto: more });
    expect(await note(less)).toMatchObject({ status: "active", sourceSessions: ["less similar"] });
    expect((await note(newer)).labels).toMatchObject([
      { candidate: more, outcome: "applied" },
      { candidate: less, outcome: "merged into a more similar note" },
    ]);
    expect((await stats()).consolidation).toEqual({
      SAME: {
        received: 2,
        dropped: 0,
        applied: 1,
        skipped: 1,
        skipped_because: { "merged into a more similar note": 1 },
        applied_similarities: [expect.closeTo(0.7, 6)],
      },
      UPDATES: NO_LABELS,
      REMOVES: NO_LABELS,
    });
  });

  test("a note with UPDATES and SAME labels replaces first, then is merged", async () => {
    await memory();
    const replaced = await addNote("replaced", EARLIER, { 1: 1 });
    const kept = await addNote("kept", EARLIER, { 2: 1 });
    const newer = await addNote("newer", NEW, { 1: 0.65, 2: 0.7 });
    // Listed the other way round.
    answer([3, 2, "SAME"], [3, 1, "UPDATES"]);
    await endOfDay(MIDNIGHT);
    expect(await note(replaced)).toMatchObject({ status: "superseded", supersededBy: newer });
    expect(await note(newer)).toMatchObject({ status: "merged", mergedInto: kept });
    const logged = await connection.db
      .select({ noteId: noteEvents.noteId, event: noteEvents.event })
      .from(noteEvents)
      .where(ne(noteEvents.event, "created"))
      .orderBy(noteEvents.id);
    expect(logged).toEqual([
      { noteId: replaced, event: "superseded" },
      { noteId: newer, event: "merged" },
      { noteId: kept, event: "merged" },
    ]);
  });

  test("a label whose older note was hidden earlier in the same pass is skipped", async () => {
    await memory();
    // In the call: 1 old, 2 first, 3 second. Second's candidates are old and first.
    const old = await addNote("old", EARLIER, { 1: 1 });
    const first = await addNote("first", NEW, { 1: 0.9 });
    const second = await addNote("second", NEW, { 1: 0.8 });
    answer([2, 1, "UPDATES"], [3, 1, "SAME"], [3, 2, "UPDATES"]);
    await endOfDay(MIDNIGHT);
    expect(await note(old)).toMatchObject({ status: "superseded", supersededBy: first });
    // Its SAME on the hidden note is skipped, and its UPDATES on first still applies.
    expect(await note(second)).toMatchObject({ status: "active" });
    expect(await note(first)).toMatchObject({ status: "superseded", supersededBy: second });
    expect((await note(second)).labels).toMatchObject([
      { candidate: first, relation: "UPDATES", outcome: "applied" },
      { candidate: old, relation: "SAME", outcome: "older note not active" },
    ]);
    expect((await stats()).consolidation).toMatchObject({
      SAME: {
        received: 1,
        applied: 0,
        skipped: 1,
        skipped_because: { "older note not active": 1 },
        applied_similarities: [],
      },
      UPDATES: {
        received: 2,
        applied: 2,
        skipped: 0,
        // First's to old, and second's to first: 0.9 and 0.8 × 0.9 + the rest.
        applied_similarities: [expect.any(Number), expect.closeTo(0.9, 6)],
      },
    });
  });

  test("a note can replace several older notes", async () => {
    await memory();
    const one = await addNote("one", EARLIER, { 1: 1 });
    const two = await addNote("two", EARLIER, { 2: 1 });
    const newer = await addNote("newer", NEW, { 1: 0.65, 2: 0.7 });
    answer([3, 1, "UPDATES"], [3, 2, "REMOVES"]);
    await endOfDay(MIDNIGHT);
    expect(await note(one)).toMatchObject({ status: "superseded", supersededBy: newer });
    expect(await note(two)).toMatchObject({ status: "removed", supersededBy: newer });
    expect(await note(newer)).toMatchObject({ status: "active" });
  });
});

describe("after consolidation", () => {
  test("a merged note's evidence message is still found through the note that kept it", async () => {
    await memory();
    await addNote("kept", EARLIER, { 1: 1 }, { sourceSessions: ["s01"], sourceMessages: ["s01:2"] });
    await addNote("merged", NEW, { 1: 0.9 }, { sourceSessions: ["s05"], sourceMessages: ["s05:3"] });
    answer([2, 1, "SAME"]);
    await endOfDay(MIDNIGHT);
    expect(await stats()).toMatchObject({
      notes: { active: 1, merged: 1, total: 2 },
      active_messages: { s01: [2], s05: [3] },
    });
  });

  test("merged_into and superseded_by point at notes of the same memory", async () => {
    await memory();
    await memory(CONSOLIDATE, D);
    // The other memory's notes are as similar, but are never candidates.
    for (const userId of [D, C]) {
      await addNote("old", EARLIER, { 1: 1 }, { userId });
      await addNote("other old", EARLIER, { 2: 1 }, { userId });
    }
    await addNote("updates", NEW, { 1: 0.9 });
    await addNote("same", NEW, { 2: 0.9 });
    // Only this memory's notes are in the call: 1 old, 2 other old, 3 updates, 4 same.
    answer([3, 1, "UPDATES"], [4, 2, "SAME"]);
    await endOfDay(MIDNIGHT);
    const linked = await connection.db.select().from(notes).where(eq(notes.userId, C));
    const ids = new Set(linked.map(({ id }) => id));
    const links = linked.flatMap(({ mergedInto, supersededBy }) => [mergedInto, supersededBy]);
    expect(links.filter((id) => id !== null)).toHaveLength(2);
    for (const id of links) if (id !== null) expect(ids.has(id)).toBe(true);
    expect(await connection.db.select().from(notes).where(eq(notes.userId, D))).toMatchObject([
      { status: "active" },
      { status: "active" },
    ]);
  });
});

describe("when it runs", () => {
  test("each note is labelled once: end-of-day again at the same time changes nothing", async () => {
    await memory();
    await addNote("old", EARLIER, { 1: 1 });
    await addNote("newer", NEW, { 1: 0.9 });
    answer([2, 1, "UPDATES"]);
    await endOfDay(MIDNIGHT);
    expect(consolidateCalls()).toHaveLength(1);
    const before = await snapshot();
    // No answer is set, so another call would fail.
    expect(await endOfDay(MIDNIGHT)).toEqual({ days_ended: 0, faded: 0 });
    expect(consolidateCalls()).toHaveLength(1);
    expect(await snapshot()).toEqual(before);
  });

  test("notes labelled before the question are not labelled again when the day ends", async () => {
    await memory();
    await addNote("old", EARLIER, { 1: 1 });
    await addNote("newer", NEW, { 1: 0.9 });
    answer([2, 1, "UPDATES"]);
    await endOfDay("2023-03-01T20:00:00");
    expect(consolidateCalls()).toHaveLength(1);
    await endOfDay(MIDNIGHT);
    expect(consolidateCalls()).toHaveLength(1);
  });

  test.each([
    ["decay on: the faded note is no candidate, so no call is made", ALL, 0],
    ["decay off: the same note is a candidate", CONSOLIDATE, 1],
  ] as const)("a note decay fades at the end of a day: %s", async (_, config, calls) => {
    await memory(config);
    // 49 days and 14 hours old at the end of 1 March, below 0.2 only with decay.
    const old = await addNote("old", "2023-01-11T10:00:00", { 1: 1 });
    await addNote("newer", NEW, { 1: 0.9 });
    if (calls) answer();
    expect(await endOfDay(MIDNIGHT)).toEqual({ days_ended: 1, faded: 1 - calls });
    expect(consolidateCalls()).toHaveLength(calls);
    expect(await note(old)).toMatchObject({ status: calls ? "active" : "faded" });
  });

  test("the extra pass before the question labels that day's notes and fades nothing", async () => {
    await memory(ALL);
    // Already below 0.2 at 20:00, but its day has not ended.
    const old = await addNote("old", "2023-01-11T10:00:00", { 1: 1 });
    const newer = await addNote("newer", NEW, { 1: 0.9 });
    answer([2, 1, "UPDATES"]);
    expect(await endOfDay("2023-03-01T20:00:00")).toEqual({ days_ended: 0, faded: 0 });
    expect(await note(old)).toMatchObject({ status: "superseded", supersededBy: newer });
    expect(await eventsOf(old)).toMatchObject([{ simTime: "2023-03-01 20:00:00" }]);
    expect((await note(newer)).labels).toHaveLength(1);
    expect(await connection.db.select().from(memUsers)).toMatchObject([
      { simTime: "2023-03-01 20:00:00" },
    ]);
  });

  test("a chat the next day has its previous day consolidated before its own calls", async () => {
    await memory();
    await addNote("old", EARLIER, { 1: 1 });
    await addNote("newer", NEW, { 1: 0.9 });
    answer([2, 1, "UPDATES"]);
    const turns = [{ role: "user", content: "Hi" }];
    await saveSession(C, { label: "s02", timestamp: "2023-03-02T10:00:00", turns }, []);
    const formats = fakeModel.sent.map((sent) => ("chat" in sent ? sent.chat.response_format : {}));
    expect(formats).toMatchObject([
      { json_schema: { name: "relations" } },
      { json_schema: { name: "facts" } },
    ]);
  });

  test("a failed labelling call leaves the day's notes unlabelled and unchanged", async () => {
    vi.spyOn(console, "error").mockImplementationOnce(() => {});
    await memory();
    const old = await addNote("old", EARLIER, { 1: 1 });
    const newer = await addNote("newer", NEW, { 1: 0.9 });
    const before = await snapshot();
    // No answer is set, so the call fails.
    const { status } = await call("POST", `/users/${C}/end-of-day`, { time: MIDNIGHT });
    expect(status).toBe(500);
    expect(await snapshot()).toEqual(before);

    // So it can run again.
    answer([2, 1, "UPDATES"]);
    expect(await endOfDay(MIDNIGHT)).toEqual({ days_ended: 1, faded: 0 });
    expect(await note(old)).toMatchObject({ status: "superseded", supersededBy: newer });
  });

  test("a day's notes are labelled with the config's settings", async () => {
    const config = {
      consolidation: { candidate_threshold: 0.5, candidates_max: 1, reasoning_effort: "low" },
    } as const;
    await memory(config);
    await addNote("0.55", EARLIER, { 1: 1 });
    await addNote("0.75", EARLIER, { 2: 1 });
    await addNote("0.45", EARLIER, { 3: 1 });
    await addNote("newer", NEW, { 1: 0.55, 2: 0.75, 3: 0.35 });
    answer();
    await endOfDay(MIDNIGHT);
    const [sent] = consolidateCalls();
    expect(sent).toMatchObject({ chat: { reasoning_effort: "low" } });
    if (!sent || !("chat" in sent)) throw new Error("Expected a call.");
    // Only the most similar note, of the two above 0.5.
    expect(sent.chat.messages[1]!.content).toContain('candidates="1"');
    expect(sent.chat.messages[1]!.content).toContain(" 0.75</note>");
    expect(sent.chat.messages[1]!.content).not.toContain(" 0.55</note>");
  });

  test("nothing is labelled in a memory without consolidation", async () => {
    await memory({});
    await addNote("old", EARLIER, { 1: 1 });
    await addNote("newer", NEW, { 1: 0.9 });
    await endOfDay(MIDNIGHT);
    expect(consolidateCalls()).toEqual([]);
    expect((await stats()).consolidation).toEqual({
      SAME: NO_LABELS,
      UPDATES: NO_LABELS,
      REMOVES: NO_LABELS,
    });
  });
});
