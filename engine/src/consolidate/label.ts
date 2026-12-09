// Consolidation, step 2 (spec section 8.3): a model says how each new note relates to its
// candidates. Nothing is changed here.
import type { Models } from "../models/client.ts";
import type { NoteWithCandidates } from "../rules/candidates.ts";
import { BadAnswer, buildRequest, type Effort, parseRelations, type Relation } from "./request.ts";

// An answer must fit in 4,000 tokens even if it lists every pair of its call. A pair with a
// reason of at most 20 words is about 45 tokens, so 8 new notes with 10 candidates each fitted.
// With a quote of at most 10 words from each note (task 3.6), a pair is about 90 tokens, so a
// call also holds at most 40 pairs. One note has at most 10 candidates (spec section 10).
const MAX_NOTES = 8;
const MAX_PAIRS = 40;

const ATTEMPTS = 3;

interface Options {
  effort: Effort;
  userId: string | null;
  // Told why each answer that is asked for again failed the check.
  onBadAnswer?: (problem: string) => void;
}

// Every pair that is not returned is unrelated. The pairs the quote check dropped are returned
// too, marked, so they can be counted.
export async function labelNotes(
  models: Models,
  notes: NoteWithCandidates[],
  options: Options,
): Promise<Relation[]> {
  const relations: Relation[] = [];
  for (const batch of inBatches(notes)) {
    relations.push(...(await labelBatch(models, batch, options)));
  }
  return relations;
}

// The notes of each call, in order. A note with no candidates has nothing to be compared with,
// so it is not sent.
export function inBatches(notes: NoteWithCandidates[]): NoteWithCandidates[][] {
  const batches: NoteWithCandidates[][] = [];
  let batch: NoteWithCandidates[] = [];
  let pairs = 0;
  for (const note of notes.filter(({ candidates }) => candidates.length > 0)) {
    if (batch.length === MAX_NOTES || pairs + note.candidates.length > MAX_PAIRS) {
      batches.push(batch);
      batch = [];
      pairs = 0;
    }
    batch.push(note);
    pairs += note.candidates.length;
  }
  if (batch.length > 0) batches.push(batch);
  return batches;
}

// A bad answer is never used: the same question is asked again.
async function labelBatch(
  models: Models,
  batch: NoteWithCandidates[],
  { effort, userId, onBadAnswer }: Options,
): Promise<Relation[]> {
  const request = buildRequest(batch, effort);
  let problem = "";
  for (let attempt = 1; attempt <= ATTEMPTS; attempt++) {
    const reply = await models.chat(request, { phase: "consolidate", userId });
    try {
      return parseRelations(reply, batch);
    } catch (error) {
      if (!(error instanceof BadAnswer)) throw error;
      problem = error.message;
      onBadAnswer?.(problem);
    }
  }
  throw new Error(`Consolidation got ${ATTEMPTS} bad answers in a row. The last one: ${problem}.`);
}
