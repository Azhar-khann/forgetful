// What each request body may contain. Every object is strict: a field that is not
// listed here is refused, so no answer-key field can reach the service (spec section 6).
import { z } from "zod";
import { memoryConfig } from "../rules/config.ts";
import { isSimulatedTime } from "../time.ts";

const simulatedTime = z
  .string()
  .refine(isSimulatedTime, "Expected a time like 2023-10-09T07:00:00, without a time zone");

export const newUserBody = z.strictObject({
  id: z.string().min(1),
  config: memoryConfig,
});

export const newSessionBody = z.strictObject({
  // Never the raw session id, which shows whether the chat holds the answer.
  label: z.string().regex(/^s\d+$/, 'Expected "s" followed by digits'),
  timestamp: simulatedTime,
  turns: z
    .array(
      z.strictObject({
        role: z.enum(["user", "assistant"]),
        content: z.string(), // a few messages in the data are empty
      }),
    )
    .min(1),
});

export const searchBody = z.strictObject({
  query: z.string().min(1),
  time: simulatedTime,
  limit: z.int().min(1).default(30),
});

export const endOfDayBody = z.strictObject({ time: simulatedTime });

export type NewSession = z.infer<typeof newSessionBody>;
