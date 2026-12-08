// What a note's strength is worth at a given time, and in a search (spec sections 8.1 and 9).
import { daysBetween } from "../time.ts";
import type { MemoryConfig } from "./config.ts";

interface Strength {
  strength: number;
  lastTouchedAt: string;
}

// The stored strength, halved for each half-life since the note was last touched. Without
// decay it is the stored strength.
export function effectiveStrength(note: Strength, time: string, { decay }: MemoryConfig): number {
  if (!decay) return note.strength;
  return note.strength * 0.5 ** (daysBetween(note.lastTouchedAt, time) / decay.half_life_days);
}

// A version without w ranks by similarity alone. There is no min() on the strength: with
// one, reinforcement alone would change nothing (spec section 9).
export function searchScore(similarity: number, effective: number, { w }: MemoryConfig): number {
  if (w === undefined) return similarity;
  return similarity * (1 - w + w * effective);
}
