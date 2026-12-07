// The record of every call's tokens and cost.
import type { Db } from "../db/connect.ts";
import { usage } from "../db/schema.ts";

export async function recordUsage(db: Db, row: typeof usage.$inferInsert): Promise<void> {
  await db.insert(usage).values(row);
}
