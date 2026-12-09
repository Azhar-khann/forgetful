// Consolidation, step 2 (spec section 8.3): a model says how each new note relates to its
// candidates. Nothing is changed here.
import type { Models } from "../models/client.ts";
import type { NoteWithCandidates } from "../rules/candidates.ts";
import { BadAnswer, buildRequest, type Effort, parseRelations, type Relation } from "./request.ts";

// With 10 candidates for each, even an answer that lists every pair fits in 4,000 tokens.
const MAX_NOTES = 8;

const ATTEMPTS = 3;

interface Options {
  effort: Effort;
  userId: string | null;
  // Told why each answer that is asked for again failed the check.
  onBadAnswer?: (problem: string) => void;
}

// Every pair that is not returned is unrelated.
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

// The notes of each call. A note with no candidates has nothing to be compared with, so it is
// not sent.
export function inBatches(notes: NoteWithCandidates[]): NoteWithCandidates[][] {
  const sent = notes.filter(({ candidates }) => candidates.length > 0);
  const batches: NoteWithCandidates[][] = [];
  for (let i = 0; i < sent.length; i += MAX_NOTES) batches.push(sent.slice(i, i + MAX_NOTES));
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
