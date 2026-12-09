// Decay (spec section 8.1): at the end of each day, the notes that have become too weak
// fade. Faded notes are kept, but they are no longer searched or touched.
import { and, eq, inArray } from "drizzle-orm";
import { noteEvents, notes } from "../db/schema.ts";
import type { Tx } from "../db/connect.ts";
import { type DayEnd, fromPostgres } from "../time.ts";
import type { EndOfDayStep, Memory } from "./clock.ts";
import { effectiveStrength } from "./strength.ts";

export const fadeNotes: EndOfDayStep = async ({ db }, memory, end) => {
  if (!memory.config.decay) return { faded: 0 };
  return { faded: await db.transaction((tx) => fade(tx, memory, end)) };
};

async function fade(tx: Tx, memory: Memory, { day, midnight }: DayEnd): Promise<number> {
  const decay = memory.config.decay!;

  const active = await tx
    .select({ id: notes.id, strength: notes.strength, lastTouchedAt: notes.lastTouchedAt })
    .from(notes)
    .where(and(eq(notes.userId, memory.id), eq(notes.status, "active")))
    .orderBy(notes.id);
  const fading = active
    .map((note) => ({ ...note, lastTouchedAt: fromPostgres(note.lastTouchedAt) }))
    .map((note) => ({ ...note, effective: effectiveStrength(note, midnight, memory.config) }))
    .filter(({ effective }) => effective < decay.fade_cutoff);
  if (fading.length === 0) return 0;

  await tx
    .update(notes)
    .set({ status: "faded" })
    .where(inArray(notes.id, fading.map(({ id }) => id)));
  await tx.insert(noteEvents).values(
    fading.map(({ id, strength, lastTouchedAt, effective }) => ({
      noteId: id,
      simTime: midnight,
      event: "faded" as const,
      details: { day, effective_strength: effective, strength, last_touched_at: lastTouchedAt },
    })),
  );
  return fading.length;
}
