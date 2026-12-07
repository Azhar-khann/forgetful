// Drops and recreates the forgetful database, then applies the migrations.
import { databaseUrl, openClient, waitForPostgres, withDatabase } from "../src/db/connect.ts";
import { applyMigrations } from "../src/db/migrate.ts";

const DATABASE = "forgetful";

const url = databaseUrl();
const named = new URL(url).pathname.slice(1);
if (named !== DATABASE) {
  throw new Error(`db:reset only resets "${DATABASE}", but DATABASE_URL names "${named}".`);
}

// A database cannot be dropped from inside itself, so connect to another one.
const adminUrl = withDatabase(url, "postgres");
await waitForPostgres(adminUrl);
const admin = openClient(adminUrl, { max: 1 });
try {
  await admin`drop database if exists ${admin(DATABASE)} with (force)`;
  await admin`create database ${admin(DATABASE)}`;
} finally {
  await admin.end();
}

await applyMigrations(url);
console.log(`Database "${DATABASE}" recreated and migrations applied.`);
