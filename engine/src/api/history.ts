// What GET /users/:id/notes/:noteId/history replies with (spec section 11): one note and
// everything that happened to it.
import { and, eq } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { noteEvents, notes } from "../db/schema.ts";
import { fromPostgres } from "../time.ts";
import { HttpError } from "./errors.ts";

export async function noteHistory(db: Db, userId: string, noteId: string) {
  // Anything longer does not fit in the column, so it cannot be a note's id.
  const id = /^\d{1,9}$/.test(noteId) ? Number(noteId) : 0;
  const [note] = await db
    .select()
    .from(notes)
    .where(and(eq(notes.id, id), eq(notes.userId, userId)));
  if (!note) throw new HttpError(404, `Memory "${userId}" has no note "${noteId}".`);

  const events = await db
    .select()
    .from(noteEvents)
    .where(eq(noteEvents.noteId, note.id))
    .orderBy(noteEvents.simTime, noteEvents.id);

  return {
    note: {
      id: note.id,
      text: note.text,
      kind: note.kind,
      status: note.status,
      strength: note.strength,
      created_at: fromPostgres(note.createdAt),
      last_touched_at: fromPostgres(note.lastTouchedAt),
      source_sessions: note.sourceSessions,
      source_messages: note.sourceMessages,
    },
    events: events.map(({ id, simTime, event, details }) => ({
      id,
      sim_time: fromPostgres(simTime),
      event,
      details,
    })),
  };
}
