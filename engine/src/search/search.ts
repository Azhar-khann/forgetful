// Searching one memory (spec section 9). Until task 2.2 the score is similarity alone.
import { and, cosineDistance, eq, sql } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { noteEvents, notes } from "../db/schema.ts";
import type { Models } from "../models/client.ts";
import { fromPostgres } from "../time.ts";

interface Search {
  userId: string;
  query: string;
  // The simulated time of the search.
  time: string;
  limit: number;
}

export async function searchNotes(
  { db, models }: { db: Db; models: Models },
  { userId, query, time, limit }: Search,
) {
  const { vectors } = await models.embed([query], { phase: "search", userId });
  const distance = cosineDistance(notes.embedding, vectors[0]!);

  const found = await db
    .select({
      id: notes.id,
      text: notes.text,
      createdAt: notes.createdAt,
      sourceSessions: notes.sourceSessions,
      sourceMessages: notes.sourceMessages,
      similarity: sql<number>`1 - (${distance})`,
    })
    .from(notes)
    .where(and(eq(notes.userId, userId), eq(notes.status, "active")))
    // The id decides between equally similar notes, so the order never varies.
    .orderBy(distance, notes.id)
    .limit(limit);

  const ranked = found.map((note) => ({ ...note, score: note.similarity }));

  if (ranked.length > 0) {
    await db.insert(noteEvents).values(
      ranked.map(({ id, similarity, score }, i) => ({
        noteId: id,
        simTime: time,
        event: "retrieved" as const,
        details: { rank: i + 1, similarity, score },
      })),
    );
  }

  return ranked.map((note) => ({
    id: note.id,
    text: note.text,
    created_at: fromPostgres(note.createdAt),
    source_sessions: note.sourceSessions,
    source_messages: note.sourceMessages,
    similarity: note.similarity,
    score: note.score,
  }));
}
