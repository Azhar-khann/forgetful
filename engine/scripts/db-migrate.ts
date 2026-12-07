import { databaseUrl, waitForPostgres } from "../src/db/connect.ts";
import { applyMigrations } from "../src/db/migrate.ts";

const url = databaseUrl();
await waitForPostgres(url);
await applyMigrations(url);
console.log("Migrations applied.");
