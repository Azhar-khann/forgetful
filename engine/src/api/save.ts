// Saving one session (spec section 6).
import { and, eq } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { noteEvents, notes, sessions } from "../db/schema.ts";
import type { Extractor } from "../extract/extract.ts";
import { sortedOnce } from "../extract/request.ts";
import type { Models } from "../models/client.ts";
import { endDays, type Memory, setClock } from "../rules/clock.ts";
import { logRepeats, messagesToSearch, touchFound, touchRepeated } from "../rules/reinforcement.ts";
import { HttpError } from "./errors.ts";
import { checkClock } from "./memory.ts";
import type { NewSession } from "./schemas.ts";

interface Services {
  db: Db;
  models: Models;
  extractor: Extractor;
}

interface Saved {
  notesCreated: number;
  // The numbers of the session's messages that produced at least one note, in order.
  messagesWithNotes: number[];
}

export async function saveSession(
  { db, models, extractor }: Services,
  userId: string,
  session: NewSession,
): Promise<Saved> {
  const { label, timestamp, turns } = session;

  // Before paying for anything.
  const before = await checkSession(db, userId, session);
  const { config } = before;

  // The days that ended before this chat come first, each with its own model calls and
  // transactions (spec section 8.3). If the chat's own calls fail, they stay done.
  await endDays({ db, models }, before, timestamp);

  // The model calls come before the transaction, so if one fails nothing is saved.
  const facts = await extractor.extractFacts(turns, timestamp, { userId });
  const { vectors } = await models.embed(
    facts.map((fact) => fact.text),
    { phase: "embed", userId },
  );
  const messages = config.reinforcement ? messagesToSearch(turns) : [];
  const { vectors: messageVectors } = await models.embed(
    messages.map((message) => message.text),
    { phase: "reinforce", userId },
  );

  await db.transaction(async (tx) => {
    // Again, because another session may have been saved during the model calls.
    const memory = await checkSession(tx, userId, session);

    await setClock(tx, memory.id, timestamp);
    await tx.insert(sessions).values({ userId, sessionLabel: label, timestamp, turns });

    // Before the new notes are saved, so that a chat never strengthens its own.
    const found = messages.map(({ number }, i) => ({ number, vector: messageVectors[i]! }));
    await touchFound(tx, memory, timestamp, found);
    const repeats = await touchRepeated(tx, memory, timestamp, vectors);
    if (facts.length === 0) return;

    const saved = await tx
      .insert(notes)
      .values(
        facts.map((fact, i) => ({
          userId,
          text: fact.text,
          kind: fact.kind,
          embedding: vectors[i]!,
          strength: 1,
          status: "active" as const,
          createdAt: timestamp,
          lastTouchedAt: timestamp,
          sourceSessions: [label],
          sourceMessages: fact.messages.map((number) => `${label}:${number}`),
        })),
      )
      .returning({ id: notes.id });
    await tx.insert(noteEvents).values(
      saved.map(({ id }) => ({
        noteId: id,
        simTime: timestamp,
        event: "created" as const,
        details: { session: label },
      })),
    );
    await logRepeats(tx, timestamp, repeats, saved.map(({ id }) => id));
  });
  return {
    notesCreated: facts.length,
    messagesWithNotes: sortedOnce(facts.flatMap((fact) => fact.messages)),
  };
}

async function checkSession(
  db: Pick<Db, "select">,
  userId: string,
  session: NewSession,
): Promise<Memory> {
  const memory = await checkClock(db, userId, session.timestamp);
  const taken = await db
    .select({ id: sessions.id })
    .from(sessions)
    .where(and(eq(sessions.userId, userId), eq(sessions.sessionLabel, session.label)));
  if (taken.length > 0) {
    throw new HttpError(409, `This memory already has a session "${session.label}".`);
  }
  return memory;
}
