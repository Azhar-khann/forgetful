import { databaseUrl, openClient, waitForPostgres, withDatabase } from "../src/db/connect.ts";
import { applyMigrations } from "../src/db/migrate.ts";

const TEST_DATABASE = "forgetful_test";

// Creates forgetful_test if it is missing, drops everything in it and applies the
// migrations. Returns its URL. The forgetful database is never touched.
export async function prepareTestDatabase(): Promise<string> {
  const adminUrl = withDatabase(databaseUrl(), "postgres");
  await waitForPostgres(adminUrl);
  const admin = openClient(adminUrl, { max: 1 });
  try {
    const found = await admin`select 1 from pg_database where datname = ${TEST_DATABASE}`;
    if (found.length === 0) await admin`create database ${admin(TEST_DATABASE)}`;
  } finally {
    await admin.end();
  }

  const url = withDatabase(databaseUrl(), TEST_DATABASE);
  const client = openClient(url, { max: 1 });
  try {
    const schemas = await client<{ name: string }[]>`
      select nspname as name from pg_namespace
      where nspname !~ '^pg_' and nspname <> 'information_schema'`;
    for (const { name } of schemas) await client`drop schema ${client(name)} cascade`;
    await client`create schema public`;
  } finally {
    await client.end();
  }

  await applyMigrations(url);
  return url;
}
