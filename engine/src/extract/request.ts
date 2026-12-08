// What is sent to Luna for one chat, and the check of what comes back.
import { createHash } from "node:crypto";
import { noteKind } from "../db/schema.ts";
import type { ChatReply, ChatRequest } from "../models/types.ts";

export interface Message {
  role: string;
  content: string;
}

export interface Fact {
  text: string;
  kind: (typeof noteKind.enumValues)[number];
  // The numbers of the messages it comes from, counted from 1 within the chat.
  messages: number[];
}

// The shape Luna's answer must have: {"facts": [{"text", "kind", "messages"}]}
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
          messages: { type: "array", items: { type: "integer" } },
        },
        required: ["text", "kind", "messages"],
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
  const messages = chat.map(
    ({ role, content }, i) => `<message number="${i + 1}" role="${role}">\n${content}\n</message>`,
  );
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

// Throws unless the answer is complete, has exactly the expected shape, and each fact
// comes from messages that exist in a chat of this many messages.
export function parseFacts({ text, finishReason }: ChatReply, messageCount: number): Fact[] {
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
  return answer.facts.map((fact: unknown) => {
    if (!isFact(fact)) {
      throw new Error(`Extraction returned a malformed fact: ${JSON.stringify(fact)}`);
    }
    const { text, kind, messages } = fact;
    if (messages.length === 0 || messages.some((n) => n < 1 || n > messageCount)) {
      throw new Error(
        "Extraction returned a fact with no message number, or one out of range " +
          `(the chat has ${messageCount} messages): ${JSON.stringify(fact)}`,
      );
    }
    return { text, kind, messages: sortedOnce(messages) };
  });
}

// In order, each number once.
export function sortedOnce(numbers: number[]): number[] {
  return [...new Set(numbers)].sort((a, b) => a - b);
}

function isFact(value: unknown): value is Fact {
  return (
    hasExactly(value, ["text", "kind", "messages"]) &&
    typeof value.text === "string" &&
    value.text.trim() !== "" &&
    (noteKind.enumValues as unknown[]).includes(value.kind) &&
    Array.isArray(value.messages) &&
    value.messages.every(Number.isInteger)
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
