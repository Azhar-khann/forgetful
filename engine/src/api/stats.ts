// What GET /users/:id/stats replies with (spec section 11).
import { and, count, eq, inArray, sql, sum } from "drizzle-orm";
import { alias } from "drizzle-orm/pg-core";
import type { Db } from "../db/connect.ts";
import { noteEvents, noteStatus, notes, usage } from "../db/schema.ts";
import { RELATIONS } from "../consolidate/request.ts";
import { sortedOnce } from "../extract/request.ts";
import type { Memory } from "../rules/clock.ts";
import type { NoteLabel } from "../rules/consolidation.ts";

export async function memoryStats(db: Db, memory: Memory) {
  return {
    clock: memory.clock,
    notes: await noteCounts(db, memory.id),
    active_messages: await activeMessages(db, memory.id),
    reinforcement: await reinforcement(db, memory.id),
    consolidation: await consolidation(db, memory.id),
    hidden_notes: await hiddenNotes(db, memory.id),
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

// The labels consolidation received, by relation: how many the quote check dropped, how many
// were applied, and why the others were skipped: an earlier label in the same pass hid one of
// their notes, or another SAME label of the same note was used (spec section 8.3). With the
// similarity of each label that was applied, which tells what similarity real repeats have
// (spec section 8.2).
async function consolidation(db: Db, userId: string) {
  const labels = await db.execute<{ relation: string; outcome: string; similarity: number }>(sql`
    select label->>'relation' as relation, label->>'outcome' as outcome,
      (label->>'similarity')::float8 as similarity
    from ${notes}, jsonb_array_elements(${notes.labels}) as label
    where ${notes.userId} = ${userId}`);
  return Object.fromEntries(
    RELATIONS.map((relation) => {
      const of = labels.filter((label) => label.relation === relation);
      const applied = of.filter(({ outcome }) => outcome === "applied");
      const dropped = of.filter(({ outcome }) => outcome === DROPPED);
      const skippedBecause: Record<string, number> = {};
      for (const { outcome } of of) {
        if (outcome !== "applied" && outcome !== DROPPED) {
          skippedBecause[outcome] = (skippedBecause[outcome] ?? 0) + 1;
        }
      }
      return [
        relation,
        {
          received: of.length,
          dropped: dropped.length,
          applied: applied.length,
          skipped: of.length - dropped.length - applied.length,
          skipped_because: skippedBecause,
          applied_similarities: applied.map(({ similarity }) => similarity).sort((a, b) => a - b),
        },
      ];
    }),
  );
}

const DROPPED: NoteLabel["outcome"] = "dropped by the quote check";

// Every note consolidation hid, with the note that hid it: for a merged note the note it was
// merged into, which also holds its messages now, and otherwise the new note that replaced or
// cancelled it. Lets scoring tell an evidence message whose note was replaced by an update from
// one with no note left (spec section 12.3).
async function hiddenNotes(db: Db, userId: string) {
  const by = alias(notes, "hidden_by");
  const rows = await db
    .select({
      id: notes.id,
      status: notes.status,
      sourceMessages: notes.sourceMessages,
      byId: by.id,
      byStatus: by.status,
      bySourceMessages: by.sourceMessages,
    })
    .from(notes)
    .innerJoin(by, eq(by.id, sql`coalesce(${notes.mergedInto}, ${notes.supersededBy})`))
    .where(
      and(eq(notes.userId, userId), inArray(notes.status, ["merged", "superseded", "removed"])),
    )
    .orderBy(notes.id);
  return rows.map((row) => ({
    id: row.id,
    status: row.status,
    source_messages: row.sourceMessages,
    hidden_by: { id: row.byId, status: row.byStatus, source_messages: row.bySourceMessages },
  }));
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
