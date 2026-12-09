// What is sent to Luna for a few new notes, and the check of what comes back.
import { z } from "zod";
import type { ChatReply, ChatRequest } from "../models/types.ts";
import type { NoteText, NoteWithCandidates } from "../rules/candidates.ts";
import { INSTRUCTIONS } from "./prompt.ts";

export type Effort = "none" | "low";

// Every other pair is unrelated, and is not listed.
export const RELATIONS = ["SAME", "UPDATES", "REMOVES"] as const;

// How a new note relates to one of its candidates. Both are note ids.
export interface Relation {
  newNote: number;
  candidate: number;
  relation: (typeof RELATIONS)[number];
  reason: string;
}

// An answer that failed the check.
export class BadAnswer extends Error {}

// The shape Luna's answer must have, as it is sent and as it is checked.
const ANSWER_SCHEMA = {
  type: "object",
  properties: {
    relations: {
      type: "array",
      items: {
        type: "object",
        properties: {
          new: { type: "integer" },
          candidate: { type: "integer" },
          relation: { type: "string", enum: RELATIONS },
          reason: { type: "string" },
        },
        required: ["new", "candidate", "relation", "reason"],
        additionalProperties: false,
      },
    },
  },
  required: ["relations"],
  additionalProperties: false,
};

const answerShape = z.strictObject({
  relations: z.array(
    z.strictObject({
      new: z.int(),
      candidate: z.int(),
      relation: z.enum(RELATIONS),
      reason: z.string(),
    }),
  ),
});

export function buildRequest(batch: NoteWithCandidates[], effort: Effort): ChatRequest {
  return {
    model: "gpt-6-luna",
    reasoning_effort: effort,
    max_completion_tokens: 4000,
    response_format: {
      type: "json_schema",
      json_schema: { name: "relations", strict: true, schema: ANSWER_SCHEMA },
    },
    messages: [
      { role: "system", content: INSTRUCTIONS },
      { role: "user", content: writeNotes(batch) },
    ],
  };
}

// Every note of the call, new notes and candidates together, each once, in the order they
// were saved. A note of the same day can be both a new note and another's candidate, and
// with two copies the model sometimes matched a note with itself (spec section 8.3).
function numberNotes(batch: NoteWithCandidates[]): NoteText[] {
  const notes = new Map<number, NoteText>();
  for (const { id, text, candidates } of batch) {
    notes.set(id, { id, text });
    for (const candidate of candidates) notes.set(candidate.id, candidate);
  }
  return [...notes.values()].sort((a, b) => a.id - b.id);
}

function writeNotes(batch: NoteWithCandidates[]): string {
  const notes = numberNotes(batch);
  const numberOf = new Map(notes.map(({ id }, i) => [id, i + 1]));
  const listed = notes.map(({ text }, i) => `<note number="${i + 1}">${text}</note>`);
  const pairs = batch.map(({ id, candidates }) => {
    const numbers = candidates.map((candidate) => numberOf.get(candidate.id)).join(", ");
    return `<new_note number="${numberOf.get(id)}" candidates="${numbers}"/>`;
  });
  return `<notes>\n${listed.join("\n")}\n</notes>\n\n<new_notes>\n${pairs.join("\n")}\n</new_notes>`;
}

// Throws a BadAnswer unless the answer is complete, has exactly the expected shape, and each
// pair in it is a new note and one of its own candidates, and appears once.
export function parseRelations(
  { text, finishReason }: ChatReply,
  batch: NoteWithCandidates[],
): Relation[] {
  if (finishReason !== "stop") {
    throw new BadAnswer(`it did not finish: the model stopped with "${finishReason}"`);
  }
  let json: unknown;
  try {
    json = JSON.parse(text);
  } catch {
    throw new BadAnswer("it is not JSON");
  }
  const answer = answerShape.safeParse(json);
  if (!answer.success) {
    throw new BadAnswer(`it has the wrong shape: ${z.prettifyError(answer.error)}`);
  }

  const notes = numberNotes(batch);
  const seen = new Set<string>();
  return answer.data.relations.map(({ new: newNumber, candidate: number, relation, reason }) => {
    const pair = `note ${newNumber} with note ${number}`;
    if (newNumber === number) throw new BadAnswer(`it pairs note ${number} with itself`);
    const newId = notes[newNumber - 1]?.id;
    const newNote = batch.find(({ id }) => id === newId);
    if (!newNote) throw new BadAnswer(`it pairs ${pair}, but note ${newNumber} is not a new note`);
    const candidate = newNote.candidates.find(({ id }) => id === notes[number - 1]?.id);
    if (!candidate) {
      throw new BadAnswer(`it pairs ${pair}, which is not one of note ${newNumber}'s candidates`);
    }
    if (seen.has(pair)) throw new BadAnswer(`it pairs ${pair} twice`);
    seen.add(pair);
    return { newNote: newNote.id, candidate: candidate.id, relation, reason };
  });
}
