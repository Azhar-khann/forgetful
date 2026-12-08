// What is sent to Luna for a few new notes, and the check of what comes back.
import { z } from "zod";
import type { ChatReply, ChatRequest } from "../models/types.ts";
import type { NoteWithCandidates } from "../rules/candidates.ts";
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
      { role: "user", content: batch.map(writeNote).join("\n\n") },
    ],
  };
}

function writeNote({ text, candidates }: NoteWithCandidates, i: number): string {
  return [
    `<new_note number="${i + 1}">`,
    text,
    ...candidates.map(
      (candidate, j) => `<candidate number="${j + 1}">${candidate.text}</candidate>`,
    ),
    "</new_note>",
  ].join("\n");
}

// Throws a BadAnswer unless the answer is complete, has exactly the expected shape, and each
// pair in it is one that was sent and appears once.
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

  const seen = new Set<string>();
  return answer.data.relations.map(({ new: newNumber, candidate: number, relation, reason }) => {
    const pair = `new note ${newNumber} with candidate ${number}`;
    const newNote = batch[newNumber - 1];
    const candidate = newNote?.candidates[number - 1];
    if (!newNote || !candidate) throw new BadAnswer(`it lists ${pair}, which was not sent`);
    if (seen.has(pair)) throw new BadAnswer(`it lists ${pair} twice`);
    seen.add(pair);
    return { newNote: newNote.id, candidate: candidate.id, relation, reason };
  });
}
