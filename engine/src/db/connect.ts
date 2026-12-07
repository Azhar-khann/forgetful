import { existsSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { drizzle } from "drizzle-orm/postgres-js";
import postgres from "postgres";
import * as schema from "./schema.ts";

const ENV_FILE = fileURLToPath(new URL("../../../.env", import.meta.url));

// DATABASE_URL from the environment or, failing that, from .env at the repo root.
export function databaseUrl(): string {
  if (!process.env.DATABASE_URL && existsSync(ENV_FILE)) process.loadEnvFile(ENV_FILE);
  const url = process.env.DATABASE_URL;
  if (!url) throw new Error("DATABASE_URL is not set. Copy it from .env.example into .env.");
  return url;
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
