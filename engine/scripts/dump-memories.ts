// Writes every note of one version's memories, with its status, links and labels, one memory
// per line, so that scoring scripts can check consolidation by hand (task 3.4). It reads the
// database and changes nothing. The memories are named by their ids only.
//   npm run memories:dump -- consolidate /path/to/notes.jsonl
import { createWriteStream } from "node:fs";
import { asc, eq, like } from "drizzle-orm";
import { connect } from "../src/db/connect.ts";
import { memUsers, notes } from "../src/db/schema.ts";
import { fromPostgres } from "../src/time.ts";

const [version, out] = process.argv.slice(2);
if (!version || !out || !/^[a-z-]+$/.test(version)) {
  console.error("Give a version and a file, for example: npm run memories:dump -- consolidate x.jsonl");
  process.exit(1);
}

const { client, db } = connect();
const file = createWriteStream(out);
try {
  const memories = await db
    .select({ id: memUsers.id })
    .from(memUsers)
    .where(like(memUsers.id, `%\\_\\_${version}`))
    .orderBy(memUsers.id);
  for (const { id } of memories) {
    const rows = await db
      .select({
        id: notes.id,
        text: notes.text,
        createdAt: notes.createdAt,
        status: notes.status,
        mergedInto: notes.mergedInto,
        supersededBy: notes.supersededBy,
        sourceMessages: notes.sourceMessages,
        labels: notes.labels,
      })
      .from(notes)
      .where(eq(notes.userId, id))
      .orderBy(asc(notes.id));
    const written = rows.map(({ createdAt, mergedInto, supersededBy, sourceMessages, ...note }) => ({
      ...note,
      created_at: fromPostgres(createdAt),
      merged_into: mergedInto,
      superseded_by: supersededBy,
      source_messages: sourceMessages,
    }));
    file.write(`${JSON.stringify({ memory: id, notes: written })}\n`);
  }
  console.log(`${memories.length} memories written to ${out}`);
} finally {
  await new Promise((resolve) => file.end(resolve));
  await client.end();
}
