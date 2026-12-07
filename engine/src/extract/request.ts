// What is sent to Luna for one chat, and the check of what comes back.
import { createHash } from "node:crypto";
import { noteIntent, noteKind } from "../db/schema.ts";
import type { ChatReply, ChatRequest } from "../models/types.ts";

export interface Message {
  role: string;
  content: string;
}

export interface Fact {
  text: string;
  kind: (typeof noteKind.enumValues)[number];
  intent: (typeof noteIntent.enumValues)[number];
}

// The shape Luna's answer must have: {"facts": [{"text", "kind", "intent"}]}
const FACTS_SCHEMA = {
  type: "object",
  properties: {
    facts: {
      type: "array",
      items: {
        type: "object",
        properties: {
          text: { type: "string" },
          kind: { type: "string", enum: noteKind.enumValues },
          intent: { type: "string", enum: noteIntent.enumValues },
        },
        required: ["text", "kind", "intent"],
        additionalProperties: false,
      },
    },
  },
  required: ["facts"],
  additionalProperties: false,
};

export function buildRequest(instructions: string, chat: Message[], day: string): ChatRequest {
  const weekday = new Date(`${day}T00:00:00Z`).toLocaleDateString("en-US", {
    weekday: "long",
    timeZone: "UTC",
  });
  const messages = chat.map(({ role, content }) => `<${role}>\n${content}\n</${role}>`);
  return {
    model: "gpt-6-luna",
    reasoning_effort: "none",
    max_completion_tokens: 4000,
    response_format: {
      type: "json_schema",
      json_schema: { name: "facts", strict: true, schema: FACTS_SCHEMA },
    },
    messages: [
      { role: "system", content: instructions },
      {
        role: "user",
        content: `The chat's date: ${day}, ${weekday}\n\n<chat>\n${messages.join("\n")}\n</chat>`,
      },
    ],
  };
}

// The request for a made-up chat holds everything that decides what Luna returns: the
// instructions, the JSON shape, the model, its settings and the layout of the chat. So
// changing any of them gives a new version.
export function extractorVersion(instructions: string): string {
  const sample = [
    { role: "user", content: "Hello" },
    { role: "assistant", content: "Hi" },
  ];
  return sha256(JSON.stringify(buildRequest(instructions, sample, "2000-01-01"))).slice(0, 12);
}

// The chat's fingerprint: the same value as chat_hash in eval/profile/profile_data.py.
export function chatHash(chat: Message[]): string {
  return sha256(JSON.stringify(chat.map(({ role, content }) => [role, content])));
}

function sha256(text: string): string {
  return createHash("sha256").update(text, "utf8").digest("hex");
}

// Throws unless the answer is complete and has exactly the expected shape.
export function parseFacts({ text, finishReason }: ChatReply): Fact[] {
  if (finishReason !== "stop") {
    throw new Error(`Extraction did not finish: the model stopped with "${finishReason}".`);
  }
  let answer: unknown;
  try {
    answer = JSON.parse(text);
  } catch (error) {
    throw new Error("Extraction returned text that is not JSON.", { cause: error });
  }
  if (!hasExactly(answer, ["facts"]) || !Array.isArray(answer.facts)) {
    throw new Error('Extraction returned something other than {"facts": [...]}.');
  }
  for (const fact of answer.facts) {
    if (!isFact(fact)) {
      throw new Error(`Extraction returned a malformed fact: ${JSON.stringify(fact)}`);
    }
  }
  return answer.facts;
}

function isFact(value: unknown): value is Fact {
  return (
    hasExactly(value, ["text", "kind", "intent"]) &&
    typeof value.text === "string" &&
    value.text.trim() !== "" &&
    (noteKind.enumValues as unknown[]).includes(value.kind) &&
    (noteIntent.enumValues as unknown[]).includes(value.intent)
  );
}

function hasExactly<Key extends string>(
  value: unknown,
  keys: Key[],
): value is Record<Key, unknown> {
  return (
    typeof value === "object" &&
    value !== null &&
    Object.keys(value).length === keys.length &&
    keys.every((key) => Object.hasOwn(value, key))
  );
}
