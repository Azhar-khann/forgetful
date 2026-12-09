// The simulated clock and the end-of-day steps (spec section 7).
import { eq } from "drizzle-orm";
import type { Db } from "../db/connect.ts";
import { memUsers } from "../db/schema.ts";
import type { Models } from "../models/client.ts";
import { type DayEnd, daysEnded } from "../time.ts";
import type { MemoryConfig } from "./config.ts";
import { consolidateStep } from "./consolidation.ts";
import { fadeNotes } from "./decay.ts";

export interface Memory {
  id: string;
  config: MemoryConfig;
  // Empty until the first chat.
  clock: string | null;
}

export interface Services {
  db: Db;
  models: Models;
}

// What a step did, for the reply to POST end-of-day.
interface StepCounts {
  faded: number;
}

// Does nothing in a memory whose config has the step's rule off. A step makes its own
// transactions, and makes no model call inside one.
export type EndOfDayStep = (services: Services, memory: Memory, end: DayEnd) => Promise<StepCounts>;

// Run in this order at the end of each day: decay first, so that a note that fades is never a
// candidate for consolidation (spec section 8.3).
export const END_OF_DAY_STEPS: EndOfDayStep[] = [fadeNotes, consolidateStep];

// Runs the end-of-day steps for each day that ended between the clock and `time`. The clock
// moves to each day's midnight once its steps are done, so if a step fails, the clock stays
// at the last day that was done, and the work can run again. Setting the clock to `time` is
// left to the caller.
export async function endDays(services: Services, memory: Memory, time: string) {
  const ends = memory.clock === null ? [] : daysEnded(memory.clock, time);
  let faded = 0;
  for (const end of ends) {
    for (const step of END_OF_DAY_STEPS) faded += (await step(services, memory, end)).faded;
    await setClock(services.db, memory.id, end.midnight);
  }
  return { daysEnded: ends.length, faded };
}

export async function setClock(db: Pick<Db, "update">, memoryId: string, time: string) {
  await db.update(memUsers).set({ simTime: time }).where(eq(memUsers.id, memoryId));
}
