// What GET /users/:id/stats replies with (spec section 11).
import { and, count, eq, sql, sum } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { noteEvents, noteStatus, notes, usage } from "../db/schema.ts";
import { RELATIONS } from "../consolidate/request.ts";
import { sortedOnce } from "../extract/request.ts";
import type { Memory } from "../rules/clock.ts";

export async function memoryStats(db: Db, memory: Memory) {
  return {
    clock: memory.clock,
    notes: await noteCounts(db, memory.id),
    active_messages: await activeMessages(db, memory.id),
    reinforcement: await reinforcement(db, memory.id),
    consolidation: await consolidation(db, memory.id),
    usage: await usageByPhase(db, memory.id),
  };
}

async function noteCounts(db: Db, userId: string) {
  const rows = await db
    .select({ status: notes.status, count: count() })
    .from(notes)
    .where(eq(notes.userId, userId))
    .groupBy(notes.status);
  const byStatus = Object.fromEntries(noteStatus.enumValues.map((status) => [status, 0]));
  let total = 0;
  for (const row of rows) {
    byStatus[row.status] = row.count;
    total += row.count;
  }
  return { ...byStatus, total };
}

// For each session label, the numbers of the messages with at least one active note.
async function activeMessages(db: Db, userId: string): Promise<Record<string, number[]>> {
  const rows = await db
    .select({ messages: notes.sourceMessages })
    .from(notes)
    .where(and(eq(notes.userId, userId), eq(notes.status, "active")));

  const numbers = new Map<string, number[]>();
  for (const message of rows.flatMap((row) => row.messages)) {
    const [label, number] = message.split(":") as [string, string];
    numbers.set(label, [...(numbers.get(label) ?? []), Number(number)]);
  }
  return Object.fromEntries(
    [...numbers]
      .sort(([a], [b]) => Number(a.slice(1)) - Number(b.slice(1)))
      .map(([label, list]) => [label, sortedOnce(list)]),
  );
}

// The touches, the strength they added, and how similar the search touches were.
async function reinforcement(db: Db, userId: string) {
  const { details } = noteEvents;
  const by = sql<"search" | "repeat">`${details}->>'by'`;
  const added = sql`(${details}->>'after')::numeric - (${details}->>'before')::numeric`;
  // Band 3 is from 0.3 up to 0.4. A similarity of exactly 1 counts in the last band.
  const band = sql<number>`least(floor((${details}->>'similarity')::numeric * 10), 9)::int`;

  const rows = await db
    .select({
      by: by.as("by"),
      band: band.as("band"),
      touches: count(),
      added: sum(added).mapWith(Number),
    })
    .from(noteEvents)
    .innerJoin(notes, eq(notes.id, noteEvents.noteId))
    .where(and(eq(notes.userId, userId), eq(noteEvents.event, "reinforced")))
    .groupBy(sql`1`, sql`2`)
    .orderBy(sql`1`, sql`2`);

  const total = (kind: "search" | "repeat") => {
    const ofKind = rows.filter((row) => row.by === kind);
    return {
      touches: ofKind.reduce((sum, row) => sum + row.touches, 0),
      strength_added: ofKind.reduce((sum, row) => sum + row.added, 0),
    };
  };
  const searchBands = rows
    .filter((row) => row.by === "search")
    .map((row) => [(row.band / 10).toFixed(1), row.touches]);
  return {
    search: { ...total("search"), similarity_bands: Object.fromEntries(searchBands) },
    repeat: total("repeat"),
  };
}

// The labels consolidation received, by relation, and how many were applied. A label is
// skipped when an earlier label in the same pass hid one of its notes, or when another SAME
// label of the same note was used (spec section 8.3).
async function consolidation(db: Db, userId: string) {
  const label = sql`jsonb_array_elements(${notes.labels})`;
  const rows = await db.execute<{ relation: string; applied: boolean; count: number }>(sql`
    select label->>'relation' as relation, label->>'outcome' = 'applied' as applied,
      count(*)::int as count
    from ${notes}, ${label} as label
    where ${notes.userId} = ${userId}
    group by 1, 2`);
  return Object.fromEntries(
    RELATIONS.map((relation) => {
      const of = rows.filter((row) => row.relation === relation);
      const received = of.reduce((total, row) => total + row.count, 0);
      const applied = of.filter((row) => row.applied).reduce((total, row) => total + row.count, 0);
      return [relation, { received, applied, skipped: received - applied }];
    }),
  );
}

// The usage table outlives a memory, so this includes the calls of any earlier memory
// with the same id.
async function usageByPhase(db: Db, userId: string) {
  const rows = await db
    .select({
      phase: usage.phase,
      calls: count(),
      input_tokens: sum(usage.inputTokens).mapWith(Number),
      output_tokens: sum(usage.outputTokens).mapWith(Number),
      cost_usd: sum(usage.costUsd).mapWith(Number),
    })
    .from(usage)
    .where(eq(usage.userId, userId))
    .groupBy(usage.phase)
    .orderBy(usage.phase);
  return Object.fromEntries(rows.map(({ phase, ...totals }) => [phase, totals]));
}
