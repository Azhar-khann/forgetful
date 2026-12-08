// A memory's config: which rules are on, and their settings (spec section 10). There are
// no defaults, so each memory's row records exactly the settings it used.
import { z } from "zod";

const decay = z.strictObject({
  half_life_days: z.number().positive(),
  fade_cutoff: z.number().min(0).max(1),
});

const reinforcement = z.strictObject({
  search_top: z.int().min(1),
  search_min_similarity: z.number().min(-1).max(1), // -1 lets every note be touched
  search_boost: z.number().min(0),
  repeat_boost: z.number().min(0),
  same_fact_threshold: z.number().min(0).max(1),
  strength_cap: z.number().min(1), // a new note's strength is 1
});

export const memoryConfig = z
  .strictObject({
    // How much strength counts in the search score.
    w: z.number().min(0).max(1).optional(),
    decay: decay.optional(),
    reinforcement: reinforcement.optional(),
  })
  .refine(({ w, decay, reinforcement }) => (w !== undefined) === Boolean(decay || reinforcement), {
    error: "w is required with decay or reinforcement, and refused without them",
    path: ["w"],
  });

export type MemoryConfig = z.infer<typeof memoryConfig>;
