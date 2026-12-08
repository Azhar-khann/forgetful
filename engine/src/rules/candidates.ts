// Consolidation, step 1 (spec section 8.3): finds the older notes that a new note might
// repeat, replace or cancel.
import { and, desc, eq, gte, lt, sql } from "drizzle-orm";
import { alias } from "drizzle-orm/pg-core";
import type { Db } from "../db/connect.ts";
import { notes } from "../db/schema.ts";

export interface NoteText {
  id: number;
  text: string;
}

export interface Candidate extends NoteText {
  similarity: number;
}

export interface NoteWithCandidates extends NoteText {
  // The most similar first.
  candidates: Candidate[];
}

// A new note's candidates are the memory's active notes saved before it, so also the earlier
// notes of its own day, that are at least this similar to it.
export async function findCandidates(
  db: Pick<Db, "select">,
  memory: { id: string },
  newNotes: NoteText[],
  { threshold, limit }: { threshold: number; limit: number },
): Promise<NoteWithCandidates[]> {
  const newer = alias(notes, "newer");
  const similarity = sql<number>`1 - (${notes.embedding} <=> ${newer.embedding})`;

  const found: NoteWithCandidates[] = [];
  for (const note of newNotes) {
    const candidates = await db
      .select({ id: notes.id, text: notes.text, similarity })
      .from(notes)
      .innerJoin(newer, and(eq(newer.userId, notes.userId), lt(notes.id, newer.id)))
      .where(
        and(
          eq(newer.id, note.id),
          eq(notes.userId, memory.id),
          eq(notes.status, "active"),
          gte(similarity, threshold),
        ),
      )
      .orderBy(desc(similarity), notes.id)
      .limit(limit);
    found.push({ ...note, candidates });
  }
  return found;
}
