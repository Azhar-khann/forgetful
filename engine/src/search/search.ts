// Searching one memory with a question (spec section 9).
import { inArray } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { noteEvents, notes } from "../db/schema.ts";
import type { Models } from "../models/client.ts";
import type { Memory } from "../rules/clock.ts";
import { fromPostgres } from "../time.ts";
import { rankNotes } from "./rank.ts";

interface Search {
  query: string;
  // The simulated time of the search.
  time: string;
  limit: number;
}

export async function searchNotes(
  { db, models }: { db: Db; models: Models },
  memory: Memory,
  { query, time, limit }: Search,
) {
  const { vectors } = await models.embed([query], { phase: "search", userId: memory.id });
  const ranked = await rankNotes(db, { memory, vector: vectors[0]!, time, limit });
  if (ranked.length === 0) return [];

  await db.insert(noteEvents).values(
    ranked.map(({ id, similarity, score }, i) => ({
      noteId: id,
      simTime: time,
      event: "retrieved" as const,
      details: { rank: i + 1, similarity, score },
    })),
  );

  const rows = await db
    .select({
      id: notes.id,
      text: notes.text,
      createdAt: notes.createdAt,
      sourceSessions: notes.sourceSessions,
      sourceMessages: notes.sourceMessages,
    })
    .from(notes)
    .where(inArray(notes.id, ranked.map(({ id }) => id)));
  const byId = new Map(rows.map((row) => [row.id, row]));

  return ranked.map(({ id, similarity, score }) => {
    const note = byId.get(id)!;
    return {
      id,
      text: note.text,
      created_at: fromPostgres(note.createdAt),
      source_sessions: note.sourceSessions,
      source_messages: note.sourceMessages,
      similarity,
      score,
    };
  });
}
