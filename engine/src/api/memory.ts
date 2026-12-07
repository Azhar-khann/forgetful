import { eq } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { memUsers } from "../db/schema.ts";
import { fromPostgres } from "../time.ts";
import { HttpError } from "./errors.ts";

// Refuses an unknown memory, and a time before the memory's clock. The clock never
// moves backwards (spec section 7). In a transaction this also locks the memory, so two
// saves cannot pass the check at the same time.
export async function checkClock(db: Pick<Db, "select">, userId: string, time: string) {
  const [memory] = await db
    .select({ simTime: memUsers.simTime })
    .from(memUsers)
    .where(eq(memUsers.id, userId))
    .for("update");
  if (!memory) throw unknownMemory(userId);

  const clock = memory.simTime && fromPostgres(memory.simTime);
  if (clock && time < clock) {
    throw new HttpError(409, `${time} is before this memory's clock, ${clock}.`);
  }
}

export function unknownMemory(userId: string): HttpError {
  return new HttpError(404, `There is no memory "${userId}".`);
}
