// Rebuilds the labelling call that labelled one new note, exactly as it was sent, from a
// consolidation memory in the database (task 3.6). It prints the call's notes with their
// numbers and the pairs it listed, so a label can be traced to the numbers behind it.
//
// The notes a later pass hid are made active again, inside a transaction that is always rolled
// back: the database is left as it was. The candidates, batches and request then come from the
// same code that made the call (findCandidates, inBatches, buildRequest).
//
// The model's answers were not kept. With --send N, the rebuilt request is sent N more times,
// after the rollback, and each raw answer is printed with what its numbers name. These calls
// are logged in usage with phase consolidate and no memory.
//   npm run call:rebuild -- q_1a1907b4__consolidate 398221 [--send 3]
import { and, eq, gte, inArray, lt, sql } from "drizzle-orm";
import { inBatches } from "../src/consolidate/label.ts";
import { buildRequest, numberNotes } from "../src/consolidate/request.ts";
import { connect } from "../src/db/connect.ts";
import { memUsers, noteEvents, notes } from "../src/db/schema.ts";
import { createModels } from "../src/models/client.ts";
import type { ChatRequest } from "../src/models/types.ts";
import { findCandidates, type NoteWithCandidates } from "../src/rules/candidates.ts";
import { fromPostgres, nextDay } from "../src/time.ts";

const [memoryId, noteArg, sendFlag, sendArg] = process.argv.slice(2);
const noteId = Number(noteArg);
const sends = sendFlag === "--send" ? Number(sendArg) : 0;
if (!memoryId || !Number.isInteger(noteId) || !(Number.isInteger(sends) && sends >= 0)) {
  console.error("Give a memory and a new note, for example: npm run call:rebuild -- q_x__consolidate 12");
  process.exit(1);
}

// Carries the rebuilt call out of the transaction it rolls back.
class RollBack extends Error {
  constructor(
    readonly request: ChatRequest,
    readonly numbers: Map<number, number>,
  ) {
    super("rolled back");
  }
}

const { client, db } = connect();
try {
  const rebuilt = await db
    .transaction(async (tx) => {
      const [memory] = await tx.select().from(memUsers).where(eq(memUsers.id, memoryId));
      const settings = memory?.config.consolidation;
      if (!settings) throw new Error(`${memoryId} is not a memory with consolidation`);
      const [note] = await tx
        .select({ createdAt: notes.createdAt })
        .from(notes)
        .where(and(eq(notes.userId, memoryId), eq(notes.id, noteId)));
      if (!note) throw new Error(`note ${noteId} is not in ${memoryId}`);
      const day = fromPostgres(note.createdAt).slice(0, 10);
      const dayStart = `${day}T00:00:00`;

      // Hidden by this day's pass or a later one: active when the call was made. Each hidden
      // note's own event names the other note; the note a merge keeps names the merged one.
      const hiddenLater = await tx
        .select({ id: noteEvents.noteId })
        .from(noteEvents)
        .innerJoin(notes, eq(notes.id, noteEvents.noteId))
        .where(
          and(
            eq(notes.userId, memoryId),
            inArray(noteEvents.event, ["merged", "superseded", "removed"]),
            sql`${noteEvents.details} ? 'other_note'`,
            sql`${noteEvents.simTime} > ${dayStart}`,
          ),
        );
      if (hiddenLater.length > 0) {
        await tx
          .update(notes)
          .set({ status: "active" })
          .where(inArray(notes.id, hiddenLater.map(({ id }) => id)));
      }

      // The day's notes, in the order they were saved: all active and unlabelled then.
      const dayNotes = await tx
        .select({ id: notes.id, text: notes.text, labels: notes.labels })
        .from(notes)
        .where(
          and(
            eq(notes.userId, memoryId),
            gte(notes.createdAt, dayStart),
            lt(notes.createdAt, `${nextDay(day)}T00:00:00`),
          ),
        )
        .orderBy(notes.id);
      const found = await findCandidates(tx, memory, dayNotes, {
        threshold: settings.candidate_threshold,
        limit: settings.candidates_max,
      });
      const batches = inBatches(found);
      const index = batches.findIndex((batch) => batch.some(({ id }) => id === noteId));
      if (index < 0) throw new Error(`note ${noteId} had no candidates, so it was in no call`);
      const batch = batches[index]!;

      checkAgainstLabels(found, dayNotes);
      const request = buildRequest(batch, settings.reasoning_effort);
      console.log(`Memory ${memoryId}, day ${day}: call ${index + 1} of ${batches.length}.\n`);
      console.log(request.messages.at(-1)!.content);
      console.log("\nWhat each number names, and what the call's new notes were labelled:\n");
      const numbers = numbered(batch);
      for (const [number, id] of numbers) {
        const labels = dayNotes.find((n) => n.id === id)?.labels ?? [];
        const isNew = batch.some((n) => n.id === id);
        console.log(`${number} = note ${id}${isNew ? " (new)" : ""}`);
        for (const label of isNew ? labels : []) {
          const other = [...numbers].find(([, i]) => i === label.candidate)?.[0];
          console.log(
            `    ${label.relation} with ${other} (note ${label.candidate}), ${label.outcome}: ${label.reason}`,
          );
        }
      }
      throw new RollBack(request, numbers);
    })
    .catch((error) => {
      if (!(error instanceof RollBack)) throw error;
      return error;
    });
  if (!rebuilt) throw new Error("the transaction was not rolled back");

  const models = createModels({ db });
  for (let i = 1; i <= sends; i++) {
    const reply = await models.chat(rebuilt.request, { phase: "consolidate", userId: null });
    console.log(`\nSent again, answer ${i} (${reply.finishReason}): ${reply.text}`);
    const { relations } = JSON.parse(reply.text) as {
      relations: { new: number; candidate: number; relation: string }[];
    };
    for (const pair of relations) {
      const name = (number: number) => `${number} = note ${rebuilt.numbers.get(number) ?? "none"}`;
      console.log(`    ${pair.relation}: new ${name(pair.new)}, candidate ${name(pair.candidate)}`);
    }
  }
} finally {
  await client.end();
}

// The numbers the request gave, from the same function that gave them.
function numbered(batch: NoteWithCandidates[]): Map<number, number> {
  return new Map(numberNotes(batch).map(({ id }, i) => [i + 1, id]));
}

// Every label the day's notes kept must name one of the rebuilt candidates, with the same
// similarity. Otherwise the rebuild is not the call that was made.
function checkAgainstLabels(
  found: NoteWithCandidates[],
  dayNotes: { id: number; labels: { candidate: number; similarity: number }[] | null }[],
) {
  for (const { id, labels } of dayNotes) {
    const candidates = found.find((n) => n.id === id)!.candidates;
    for (const label of labels ?? []) {
      const candidate = candidates.find((c) => c.id === label.candidate);
      if (!candidate || Math.abs(candidate.similarity - label.similarity) > 1e-9) {
        throw new Error(`note ${id}'s label with ${label.candidate} is not among the rebuilt candidates`);
      }
    }
    if (labels === null) throw new Error(`note ${id} was never labelled`);
  }
}
