// Decay (spec section 8.1): at the end of each day, the notes that have become too weak
// fade. Faded notes are kept, but they are no longer searched or touched.
import { and, eq, inArray } from "drizzle-orm";
import { noteEvents, notes } from "../db/schema.ts";
import { fromPostgres } from "../time.ts";
import type { EndOfDayStep } from "./clock.ts";
import { effectiveStrength } from "./strength.ts";

export const fadeNotes: EndOfDayStep = async (tx, memory, { day, midnight }) => {
  const { decay } = memory.config;
  if (!decay) return { faded: 0 };

  const active = await tx
    .select({ id: notes.id, strength: notes.strength, lastTouchedAt: notes.lastTouchedAt })
    .from(notes)
    .where(and(eq(notes.userId, memory.id), eq(notes.status, "active")))
    .orderBy(notes.id);
  const fading = active
    .map((note) => ({ ...note, lastTouchedAt: fromPostgres(note.lastTouchedAt) }))
    .map((note) => ({ ...note, effective: effectiveStrength(note, midnight, memory.config) }))
    .filter(({ effective }) => effective < decay.fade_cutoff);
  if (fading.length === 0) return { faded: 0 };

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
  return { faded: fading.length };
};
