// Consolidation (spec section 8.3): at the end of each day, the day's new notes are labelled
// against older notes that are similar to them, and the labels hide the notes they make
// unnecessary: an older note a new one replaces or cancels, or a new note that repeats an
// older one.
//
// The model calls are made before any transaction, and the labels are applied in one
// transaction for the day, which checks that each note is still active. If a call fails, the
// day's notes stay unlabelled and unchanged, so the work can run again.
import { and, eq, gte, inArray, isNull, lt } from "drizzle-orm";
import { labelNotes } from "../consolidate/label.ts";
import type { Relation } from "../consolidate/request.ts";
import type { Tx } from "../db/connect.ts";
import { noteEvents, notes } from "../db/schema.ts";
import { fromPostgres, nextDay } from "../time.ts";
import { findCandidates, type NoteWithCandidates } from "./candidates.ts";
import type { EndOfDayStep, Memory, Services } from "./clock.ts";
import { effectiveStrength } from "./strength.ts";

// A label a note got as a new note, as it is kept on the note, with what became of it.
export interface NoteLabel {
  candidate: number;
  relation: Relation["relation"];
  reason: string;
  similarity: number;
  // From task 3.6 on: the model's quote from each note.
  quotes?: Relation["quotes"];
  outcome: Outcome;
  // Only on a pair the quote check dropped: why.
  quote_problem?: string;
}

type Outcome =
  // Its quotes did not name the notes its numbers name, so it was never applied.
  | "dropped by the quote check"
  | "applied"
  // Another label hid it earlier in the same pass.
  | "older note not active"
  | "new note not active"
  // A note can be merged into only one other.
  | "merged into a more similar note";

// The step at the end of each day, after decay, so faded notes are never candidates.
export const consolidateStep: EndOfDayStep = async (services, memory, { day, midnight }) => {
  await consolidate(services, memory, day, midnight);
  return { faded: 0 };
};

// Labels the day's active notes that are not labelled yet, and applies the labels as of
// `time`. Before the question, it also runs for the question's own day (spec section 8.3).
export async function consolidate(
  { db, models }: Services,
  memory: Memory,
  day: string,
  time: string,
): Promise<void> {
  const settings = memory.config.consolidation;
  if (!settings) return;

  const newNotes = await db
    .select({ id: notes.id, text: notes.text })
    .from(notes)
    .where(
      and(
        eq(notes.userId, memory.id),
        eq(notes.status, "active"),
        isNull(notes.labels),
        gte(notes.createdAt, `${day}T00:00:00`),
        lt(notes.createdAt, `${nextDay(day)}T00:00:00`),
      ),
    )
    .orderBy(notes.id);
  if (newNotes.length === 0) return;

  const found = await findCandidates(db, memory, newNotes, {
    threshold: settings.candidate_threshold,
    limit: settings.candidates_max,
  });
  const relations = await labelNotes(models, found, {
    effort: settings.reasoning_effort,
    userId: memory.id,
  });
  await db.transaction((tx) => applyLabels(tx, memory, found, relations, time));
}

interface NoteState {
  id: number;
  status: string;
  strength: number;
  lastTouchedAt: string;
  sourceSessions: string[];
  sourceMessages: string[];
}

// The new notes in the order they were saved. For each, its UPDATES and REMOVES first, then at
// most one SAME (spec section 8.3, step 3).
async function applyLabels(
  tx: Tx,
  memory: Memory,
  newNotes: NoteWithCandidates[],
  relations: Relation[],
  time: string,
): Promise<void> {
  const ids = new Set(
    newNotes.flatMap(({ id, candidates }) => [id, ...candidates.map((candidate) => candidate.id)]),
  );
  const rows = await tx
    .select({
      id: notes.id,
      status: notes.status,
      strength: notes.strength,
      lastTouchedAt: notes.lastTouchedAt,
      sourceSessions: notes.sourceSessions,
      sourceMessages: notes.sourceMessages,
      labels: notes.labels,
    })
    .from(notes)
    .where(and(eq(notes.userId, memory.id), inArray(notes.id, [...ids])))
    .for("update");
  // Kept up to date as the labels are applied, so a later label sees what an earlier one did.
  const state = new Map<number, NoteState>(
    rows.map((row) => [row.id, { ...row, lastTouchedAt: fromPostgres(row.lastTouchedAt) }]),
  );
  const isActive = (id: number) => state.get(id)?.status === "active";
  const unlabelled = new Set(rows.filter((row) => row.labels === null).map(({ id }) => id));

  for (const note of newNotes) {
    // Labelled meanwhile by another request: its labels were applied then.
    if (!unlabelled.has(note.id)) continue;
    const similarity = new Map(note.candidates.map(({ id, similarity }) => [id, similarity]));
    const listed = relations
      .filter(({ newNote }) => newNote === note.id)
      .map(({ candidate, relation, reason, quotes, dropped }) => ({
        label: { candidate, relation, reason, similarity: similarity.get(candidate)!, quotes },
        dropped,
      }));
    const done: NoteLabel[] = [];
    const record = (label: Label, outcome: Outcome) => done.push({ ...label, outcome });

    // A dropped pair leaves both notes as they are.
    for (const { label, dropped } of listed) {
      if (dropped === null) continue;
      done.push({ ...label, outcome: "dropped by the quote check", quote_problem: dropped });
    }
    const labels = listed.filter(({ dropped }) => dropped === null).map(({ label }) => label);

    for (const label of labels.filter(({ relation }) => relation !== "SAME")) {
      if (!isActive(note.id)) record(label, "new note not active");
      else if (!isActive(label.candidate)) record(label, "older note not active");
      else {
        await hide(tx, state.get(label.candidate)!, note.id, label, time);
        record(label, "applied");
      }
    }

    // The most similar first, then the oldest.
    const same = labels
      .filter(({ relation }) => relation === "SAME")
      .sort((a, b) => b.similarity - a.similarity || a.candidate - b.candidate);
    let merged = false;
    for (const label of same) {
      if (merged) record(label, "merged into a more similar note");
      else if (!isActive(note.id)) record(label, "new note not active");
      else if (!isActive(label.candidate)) record(label, "older note not active");
      else {
        await merge(tx, memory, state.get(note.id)!, state.get(label.candidate)!, label, time);
        merged = true;
        record(label, "applied");
      }
    }

    await tx.update(notes).set({ labels: done }).where(eq(notes.id, note.id));
  }
}

type Label = Omit<NoteLabel, "outcome" | "quote_problem">;

// UPDATES and REMOVES hide the older note. The new note stays active.
async function hide(tx: Tx, older: NoteState, newId: number, label: Label, time: string) {
  const status = label.relation === "UPDATES" ? "superseded" : "removed";
  older.status = status;
  await tx.update(notes).set({ status, supersededBy: newId }).where(eq(notes.id, older.id));
  await tx.insert(noteEvents).values({
    noteId: older.id,
    simTime: time,
    event: status,
    details: eventDetails(newId, label),
  });
}

// SAME hides the new note. The older note takes over its sources, and the larger of the two
// strengths. Both strengths are counted as of the later of the two last touches, which becomes
// the older note's, so its strength does not decay twice over the same days.
async function merge(
  tx: Tx,
  memory: Memory,
  newer: NoteState,
  kept: NoteState,
  label: Label,
  time: string,
) {
  const lastTouchedAt = [kept.lastTouchedAt, newer.lastTouchedAt].sort().at(-1)!;
  const strengthOf = (note: NoteState) => effectiveStrength(note, lastTouchedAt, memory.config);
  const before = strengthOf(kept);
  const after = Math.max(before, strengthOf(newer));
  const once = (values: string[]) => [...new Set(values)];
  Object.assign(kept, {
    strength: after,
    lastTouchedAt,
    sourceSessions: once([...kept.sourceSessions, ...newer.sourceSessions]),
    sourceMessages: once([...kept.sourceMessages, ...newer.sourceMessages]),
  });
  newer.status = "merged";

  const { strength, sourceSessions, sourceMessages } = kept;
  await tx
    .update(notes)
    .set({ strength, lastTouchedAt, sourceSessions, sourceMessages })
    .where(eq(notes.id, kept.id));
  await tx
    .update(notes)
    .set({ status: "merged", mergedInto: kept.id })
    .where(eq(notes.id, newer.id));
  await tx.insert(noteEvents).values([
    { noteId: newer.id, simTime: time, event: "merged", details: eventDetails(kept.id, label) },
    {
      noteId: kept.id,
      simTime: time,
      event: "merged",
      details: { merged_note: newer.id, before, after },
    },
  ]);
}

// The event on the hidden note.
const eventDetails = (otherNote: number, { relation, reason, similarity }: Label) => ({
  other_note: otherNote,
  relation,
  reason,
  similarity,
});
