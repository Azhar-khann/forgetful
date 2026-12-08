import { setTimeout as sleep } from "node:timers/promises";
import { drizzle } from "drizzle-orm/postgres-js";
import postgres from "postgres";
import { requireEnv } from "../env.ts";
import * as schema from "./schema.ts";

export function databaseUrl(): string {
  return requireEnv("DATABASE_URL");
}

// The same server, but a different database.
export function withDatabase(url: string, database: string): string {
  const changed = new URL(url);
  changed.pathname = `/${database}`;
  return changed.toString();
}

export function openClient(url: string, options: postgres.Options<{}> = {}) {
  // Postgres notices ("schema does not exist, skipping") are only noise here.
  return postgres(url, { onnotice: () => {}, ...options });
}

export function connect(url: string = databaseUrl()) {
  const client = openClient(url);
  return { client, db: drizzle(client, { schema }) };
}

export type Db = ReturnType<typeof connect>["db"];
export type Tx = Parameters<Parameters<Db["transaction"]>[0]>[0];

// Errors that mean "Postgres is still starting". Anything else, such as a wrong
// password, fails at once.
const STARTING_UP = new Set([
  "ECONNREFUSED",
  "ECONNRESET",
  "CONNECTION_CLOSED",
  "CONNECT_TIMEOUT",
  "57P03", // the database system is starting up
]);

// `docker compose up -d` returns before a new Postgres accepts connections.
export async function waitForPostgres(url: string, seconds = 30): Promise<void> {
  const deadline = performance.now() + seconds * 1000;
  for (;;) {
    const client = openClient(url, { max: 1, connect_timeout: 2 });
    try {
      await client`select 1`;
      return;
    } catch (error) {
      const code = (error as { code?: string }).code ?? "";
      if (!STARTING_UP.has(code)) throw error;
      if (performance.now() > deadline) {
        throw new Error(
          `Postgres did not answer within ${seconds} seconds. Is it running? Try: npm run db:up`,
          { cause: error },
        );
      }
      await sleep(500);
    } finally {
      await client.end({ timeout: 1 });
    }
  }
}
