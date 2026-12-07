// Drops and recreates the forgetful database, then applies the migrations.
// Refuses if the usage table records real spending, unless run with --force.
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

if (!process.argv.includes("--force")) {
  const { calls, dollars } = await recordedSpending();
  if (calls > 0) {
    console.error(
      `Refused: the usage table records spending (paid calls: ${calls}, total: $${dollars}). ` +
        "A reset would erase that record, and the spending cap would start again from zero.\n" +
        "To reset anyway: npm run db:reset -- --force",
    );
    process.exit(1);
  }
}

const admin = openClient(adminUrl, { max: 1 });
try {
  await admin`drop database if exists ${admin(DATABASE)} with (force)`;
  await admin`create database ${admin(DATABASE)}`;
} finally {
  await admin.end();
}

await applyMigrations(url);
console.log(`Database "${DATABASE}" recreated and migrations applied.`);

// Only a missing database or a missing usage table counts as nothing spent. Any
// other error stops the reset.
async function recordedSpending(): Promise<{ calls: number; dollars: string }> {
  const nothing = { calls: 0, dollars: "0" };
  const client = openClient(url, { max: 1 });
  try {
    const [table] = await client`select to_regclass('public.usage') as name`;
    if (!table?.name) return nothing;
    const [row] = await client<{ calls: number; dollars: string }[]>`
      select count(*)::int as calls, trim_scale(coalesce(sum(cost_usd), 0))::text as dollars
      from usage where cost_usd > 0`;
    return row ?? nothing;
  } catch (error) {
    if ((error as { code?: string }).code === "3D000") return nothing; // no such database
    throw error;
  } finally {
    await client.end();
  }
}
