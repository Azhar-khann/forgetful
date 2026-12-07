// The record of what was spent, and the cap on it.
import { sum } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { usage } from "../db/schema.ts";

// Spec section 13: the memory service's cap. Tests pass their own cap instead.
export const ENGINE_CAP_USD = 75;

export async function totalSpentUsd(db: Db): Promise<number> {
  const [row] = await db.select({ total: sum(usage.costUsd) }).from(usage);
  return Number(row?.total ?? 0);
}

// Calls running at the same time are each checked before any of them is recorded,
// so together they can end slightly above the cap.
export async function refuseAtCap(db: Db, capUsd: number): Promise<void> {
  const spent = await totalSpentUsd(db);
  if (spent >= capUsd) {
    throw new Error(`Refused: the spending cap is $${capUsd} and $${spent} is already spent.`);
  }
}

export async function recordUsage(db: Db, row: typeof usage.$inferInsert): Promise<void> {
  await db.insert(usage).values(row);
}
