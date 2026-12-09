// The memory service on a free port, with the test database and the fake model.
import type { Server } from "node:http";
import type { AddressInfo } from "node:net";
import { afterAll, beforeAll, beforeEach, expect } from "vitest";
import { createApp } from "../src/api/app.ts";
import { connect } from "../src/db/connect.ts";
import { extractions, memUsers, usage } from "../src/db/schema.ts";
import type { Fact } from "../src/extract/request.ts";
import { createModels } from "../src/models/client.ts";
import { fakeModel } from "../src/models/fake.ts";
import { type ChatParams, EMBEDDING_SIZE } from "../src/models/types.ts";
import type { MemoryConfig } from "../src/rules/config.ts";
import { prepareTestDatabase } from "./testDb.ts";

export let connection: ReturnType<typeof connect>;
let url: string;

// Call this once in a test file. Every test starts with an empty database.
export function useTestApp(): void {
  let server: Server;

  beforeAll(async () => {
    connection = connect(await prepareTestDatabase());
    const { db } = connection;
    const app = createApp({ db, models: createModels({ db }) });
    await new Promise<void>((resolve) => {
      server = app.listen(0, "127.0.0.1", () => resolve());
    });
    url = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  }, 60_000);

  afterAll(async () => {
    await new Promise((resolve) => server?.close(resolve));
    await connection?.client.end();
  });

  beforeEach(async () => {
    for (const table of [memUsers, extractions, usage]) await connection.db.delete(table);
    fakeModel.reset();
  });
}

export async function call(method: string, path: string, body?: unknown) {
  const response = await fetch(url + path, {
    method,
    headers: { "content-type": "application/json" },
    body: typeof body === "string" ? body : JSON.stringify(body),
  });
  const text = await response.text();
  return { status: response.status, body: text === "" ? undefined : JSON.parse(text) };
}

export const createMemory = (id: string, config: MemoryConfig = {}) =>
  call("POST", "/users", { id, config });

// Sets the facts that the next chat's extraction will return.
export const addFacts = (reply: Fact[]) =>
  fakeModel.addReply(JSON.stringify({ facts: reply }));

export async function saveSession(id: string, body: object, reply: Fact[]) {
  addFacts(reply);
  const response = await call("POST", `/users/${id}/sessions`, body);
  expect(response.status).toBe(201);
}

// The configs in spec section 10.
export const DECAY = {
  w: 0.5,
  decay: { half_life_days: 21, fade_cutoff: 0.2 },
} satisfies MemoryConfig;

export const REINFORCE = {
  w: 0.5,
  reinforcement: {
    search_top: 5,
    search_min_similarity: 0.3,
    search_boost: 0.1,
    repeat_boost: 0.5,
    same_fact_threshold: 0.85,
    strength_cap: 2,
  },
} satisfies MemoryConfig;

export const BOTH = { ...DECAY, ...REINFORCE } satisfies MemoryConfig;

export const CONSOLIDATE = {
  consolidation: { candidate_threshold: 0.6, candidates_max: 10, reasoning_effort: "none" },
} satisfies MemoryConfig;

export const ALL = { ...BOTH, ...CONSOLIDATE } satisfies MemoryConfig;

// A vector with this similarity to vectorAt(1). Two vectors on different axes have the
// product of their similarities to each other.
export function vectorAt(similarity: number, axis = 1): number[] {
  const vector: number[] = Array(EMBEDDING_SIZE).fill(0);
  vector[0] = similarity;
  vector[axis] = Math.sqrt(1 - similarity ** 2);
  return vector;
}

// A labelling answer (spec section 8.3, step 2), written when the request it answers is known.
// Each pair that has no quotes gets the whole text of each of its two notes, as the request
// numbers them, so it passes the quote check. Anything else in the answer is left as it is.
export function quoted(answer: unknown) {
  return (request: ChatParams): string => {
    const content = request.messages.at(-1)!.content as string;
    const texts = new Map(
      [...content.matchAll(/<note number="(\d+)">(.*?)<\/note>/g)].map(([, n, text]) => [
        Number(n),
        text!,
      ]),
    );
    const withQuotes = (pair: unknown) => {
      if (typeof pair !== "object" || pair === null || "new_quote" in pair) return pair;
      const { new: newNumber, candidate } = pair as { new?: unknown; candidate?: unknown };
      return {
        ...pair,
        new_quote: texts.get(newNumber as number) ?? "",
        candidate_quote: texts.get(candidate as number) ?? "",
      };
    };
    const { relations } = (answer ?? {}) as { relations?: unknown };
    if (!Array.isArray(relations)) return JSON.stringify(answer);
    return JSON.stringify({ ...(answer as object), relations: relations.map(withQuotes) });
  };
}
