// Comparing one memory's notes with a vector (spec section 9).
import { and, cosineDistance, eq, sql } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { notes } from "../db/schema.ts";
import type { Memory } from "../rules/clock.ts";
import { effectiveStrength, searchScore } from "../rules/strength.ts";
import { fromPostgres } from "../time.ts";

export interface ComparedNote {
  id: number;
  similarity: number;
  // Its strength at the time of the comparison.
  effective: number;
  score: number;
}

interface Comparison {
  memory: Memory;
  vector: number[];
  time: string;
}

// Every active note of the memory. There is no vector index, on purpose (spec section 5).
export async function compareNotes(
  db: Pick<Db, "select">,
  { memory, vector, time }: Comparison,
): Promise<ComparedNote[]> {
  const active = await db
    .select({
      id: notes.id,
      strength: notes.strength,
      lastTouchedAt: notes.lastTouchedAt,
      similarity: sql<number>`1 - (${cosineDistance(notes.embedding, vector)})`,
    })
    .from(notes)
    .where(and(eq(notes.userId, memory.id), eq(notes.status, "active")));

  return active.map(({ id, strength, lastTouchedAt, similarity }) => {
    const touched = { strength, lastTouchedAt: fromPostgres(lastTouchedAt) };
    const effective = effectiveStrength(touched, time, memory.config);
    return { id, similarity, effective, score: searchScore(similarity, effective, memory.config) };
  });
}

// The notes with the best scores, best first. With minSimilarity, only those at least this
// similar count, whatever their score.
export async function rankNotes(
  db: Pick<Db, "select">,
  { limit, minSimilarity, ...comparison }: Comparison & { limit: number; minSimilarity?: number },
): Promise<ComparedNote[]> {
  return (await compareNotes(db, comparison))
    .filter(({ similarity }) => minSimilarity === undefined || similarity >= minSimilarity)
    // The id decides between equal scores, so the order never varies.
    .sort((a, b) => b.score - a.score || a.id - b.id)
    .slice(0, limit);
}
