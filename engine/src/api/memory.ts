import { eq } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { memUsers } from "../db/schema.ts";
import type { Memory } from "../rules/clock.ts";
import { fromPostgres } from "../time.ts";
import { HttpError } from "./errors.ts";

// Refuses an unknown memory. In a transaction this also locks the memory, so two
// requests cannot change it at the same time.
export async function findMemory(db: Pick<Db, "select">, userId: string): Promise<Memory> {
  const [row] = await db.select().from(memUsers).where(eq(memUsers.id, userId)).for("update");
  if (!row) throw unknownMemory(userId);
  return { id: row.id, config: row.config, clock: row.simTime && fromPostgres(row.simTime) };
}

// Also refuses a time before the memory's clock, which never moves backwards (spec
// section 7).
export async function checkClock(
  db: Pick<Db, "select">,
  userId: string,
  time: string,
): Promise<Memory> {
  const memory = await findMemory(db, userId);
  if (memory.clock && time < memory.clock) {
    throw new HttpError(409, `${time} is before this memory's clock, ${memory.clock}.`);
  }
  return memory;
}

export function unknownMemory(userId: string): HttpError {
  return new HttpError(404, `There is no memory "${userId}".`);
}
