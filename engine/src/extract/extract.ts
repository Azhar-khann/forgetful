// Fact extraction with its cache (spec section 6): a chat is extracted once for each
// day it appears on, and the facts are then shared by every memory.
import { and, eq } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { extractions } from "../db/schema.ts";
import type { Models } from "../models/client.ts";
import { INSTRUCTIONS } from "./prompt.ts";
import {
  buildRequest,
  chatHash,
  extractorVersion,
  type Fact,
  type Message,
  parseFacts,
} from "./request.ts";

interface Options {
  db: Db;
  models: Models;
  // For tests. Real runs leave it out.
  instructions?: string;
}

export function createExtractor({ db, models, instructions = INSTRUCTIONS }: Options) {
  const version = extractorVersion(instructions);

  // chatTime is the chat's simulated time, for example "2023-10-09T07:00:00". Only its
  // day is used.
  async function extractFacts(
    chat: Message[],
    chatTime: string,
    { userId }: { userId: string | null },
  ): Promise<Fact[]> {
    const day = chatTime.slice(0, 10);
    const key = { sessionHash: chatHash(chat), chatDate: day, extractorVersion: version };

    const cached = await findFacts(key);
    if (cached) return cached;

    const reply = await models.chat(buildRequest(instructions, chat, day), {
      phase: "extract",
      userId,
    });
    const facts = parseFacts(reply, chat.length);

    const inserted = await db
      .insert(extractions)
      .values({
        ...key,
        facts,
        inputTokens: reply.tokens.input,
        outputTokens: reply.tokens.output,
      })
      .onConflictDoNothing()
      .returning();
    if (inserted.length > 0) return facts;

    // Another save of the same chat finished first. Use its facts, so that every
    // memory gets the same ones.
    return (await findFacts(key)) ?? facts;
  }

  async function findFacts(key: {
    sessionHash: string;
    chatDate: string;
    extractorVersion: string;
  }): Promise<Fact[] | undefined> {
    const [row] = await db
      .select({ facts: extractions.facts })
      .from(extractions)
      .where(
        and(
          eq(extractions.sessionHash, key.sessionHash),
          eq(extractions.chatDate, key.chatDate),
          eq(extractions.extractorVersion, key.extractorVersion),
        ),
      );
    // Only facts that passed parseFacts are ever saved.
    return row?.facts as Fact[] | undefined;
  }

  return { version, extractFacts };
}

export type Extractor = ReturnType<typeof createExtractor>;
