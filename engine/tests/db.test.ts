import { count, eq } from "drizzle-orm";
import { afterAll, beforeAll, describe, expect, test } from "vitest";
import { connect } from "../src/db/connect.ts";
import { extractions, memUsers, noteEvents, notes, sessions, usage } from "../src/db/schema.ts";
import { prepareTestDatabase } from "./testDb.ts";

let connection: ReturnType<typeof connect>;

beforeAll(async () => {
  connection = connect(await prepareTestDatabase());
}, 60_000);

afterAll(async () => {
  await connection?.client.end();
});

const numbers = (length: number) => Array.from({ length }, (_, i) => i / length);

function note(userId: string, embedding = numbers(1536)): typeof notes.$inferInsert {
  return {
    userId,
    text: "On 2023-05-20 the user said they moved from Lahore to Dubai.",
    kind: "user_fact",
    intent: "update",
    embedding,
    createdAt: "2023-05-20 02:21:00",
    lastTouchedAt: "2023-05-20 02:21:00",
    sourceSessions: ["s01"],
  };
}

describe("migrations", () => {
  test("create the six tables", async () => {
    const rows = await connection.client<{ name: string }[]>`
      select table_name as name from information_schema.tables
      where table_schema = 'public' order by table_name`;
    expect(rows.map((row) => row.name)).toEqual([
      "extractions",
      "mem_users",
      "note_events",
      "notes",
      "sessions",
      "usage",
    ]);
  });

  test("install the vector extension", async () => {
    const rows = await connection.client`select 1 from pg_extension where extname = 'vector'`;
    expect(rows).toHaveLength(1);
  });

  test("give notes.embedding the type vector(1536)", async () => {
    const [row] = await connection.client<{ type: string }[]>`
      select format_type(atttypid, atttypmod) as type from pg_attribute
      where attrelid = 'notes'::regclass and attname = 'embedding'`;
    expect(row?.type).toBe("vector(1536)");
  });
});

describe("notes.embedding", () => {
  beforeAll(async () => {
    await connection.db.insert(memUsers).values({ id: "q_embedding__plain", config: {} });
  });

  test("accepts 1,536 numbers", async () => {
    const [saved] = await connection.db
      .insert(notes)
      .values(note("q_embedding__plain"))
      .returning();
    expect(saved?.embedding).toHaveLength(1536);
    // The simulated time comes back exactly as it went in.
    expect(saved?.createdAt).toBe("2023-05-20 02:21:00");
  });

  test("rejects 1,535 numbers", async () => {
    await expect(
      connection.db.insert(notes).values(note("q_embedding__plain", numbers(1535))),
    ).rejects.toMatchObject({
      cause: { message: expect.stringContaining("expected 1536 dimensions, not 1535") },
    });
  });
});

describe("deleting a mem_users row", () => {
  // One session, two notes (the second merged into the first), an event for each
  // note, and one usage row.
  async function createMemory(userId: string) {
    const { db } = connection;
    await db.insert(memUsers).values({ id: userId, config: {} });
    await db.insert(sessions).values({
      userId,
      sessionLabel: "s01",
      timestamp: "2023-05-20 02:21:00",
      turns: [{ role: "user", content: "I moved to Dubai." }],
    });
    const [older] = await db.insert(notes).values(note(userId)).returning();
    const [newer] = await db
      .insert(notes)
      .values({ ...note(userId), status: "merged", mergedInto: older!.id })
      .returning();
    await db.insert(noteEvents).values(
      [older!, newer!].map(({ id }) => ({
        noteId: id,
        simTime: "2023-05-20 02:21:00",
        event: "created" as const,
      })),
    );
    await db.insert(usage).values({
      userId,
      phase: "extract",
      model: "fake",
      inputTokens: 10,
      outputTokens: 5,
      reasoningTokens: 0,
      costUsd: 0.00000002,
      durationMs: 1,
    });
  }

  async function countRows(userId: string) {
    const { db } = connection;
    const [s] = await db.select({ n: count() }).from(sessions).where(eq(sessions.userId, userId));
    const [n] = await db.select({ n: count() }).from(notes).where(eq(notes.userId, userId));
    const [u] = await db.select({ n: count() }).from(usage).where(eq(usage.userId, userId));
    return { sessions: s!.n, notes: n!.n, usage: u!.n };
  }

  test("deletes its sessions, notes and note_events, and nothing else", async () => {
    const { db } = connection;
    await createMemory("q_gone__plain");
    await createMemory("q_kept__plain");
    await db.insert(extractions).values({
      sessionHash: "abc",
      chatDate: "2023-05-20",
      extractorVersion: "v1",
      facts: [],
      inputTokens: 10,
      outputTokens: 5,
    });
    expect(await db.$count(noteEvents)).toBe(4);

    await db.delete(memUsers).where(eq(memUsers.id, "q_gone__plain"));

    expect(await countRows("q_gone__plain")).toEqual({ sessions: 0, notes: 0, usage: 1 });
    expect(await countRows("q_kept__plain")).toEqual({ sessions: 1, notes: 2, usage: 1 });
    expect(await db.$count(noteEvents)).toBe(2);
    expect(await db.$count(extractions)).toBe(1);
  });
});
