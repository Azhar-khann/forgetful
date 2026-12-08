// The simulated clock and the end-of-day steps (spec section 7).
import { eq } from "drizzle-orm";
import type { Tx } from "../db/connect.ts";
import { memUsers } from "../db/schema.ts";
import { type DayEnd, daysEnded } from "../time.ts";
import type { MemoryConfig } from "./config.ts";
import { fadeNotes } from "./decay.ts";

export interface Memory {
  id: string;
  config: MemoryConfig;
  // Empty until the first chat.
  clock: string | null;
}

// What a step did, for the reply to POST end-of-day.
interface StepCounts {
  faded: number;
}

// Does nothing in a memory whose config has the step's rule off.
export type EndOfDayStep = (tx: Tx, memory: Memory, end: DayEnd) => Promise<StepCounts>;

// Run in this order at the end of each day. Phase 3 adds consolidation.
export const END_OF_DAY_STEPS: EndOfDayStep[] = [fadeNotes];

// Moves a memory's clock to a time that is not before it, after running the end-of-day
// steps for each day that ended on the way.
export async function moveClock(tx: Tx, memory: Memory, time: string) {
  const ends = memory.clock === null ? [] : daysEnded(memory.clock, time);
  let faded = 0;
  for (const end of ends) {
    for (const step of END_OF_DAY_STEPS) faded += (await step(tx, memory, end)).faded;
  }
  await tx.update(memUsers).set({ simTime: time }).where(eq(memUsers.id, memory.id));
  return { daysEnded: ends.length, faded };
}
