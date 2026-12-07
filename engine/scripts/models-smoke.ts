// One live check of src/models: a short gpt-6-luna call, a long one that shows prompt
// caching is off, and one embedding. It costs far less than one cent.
import { gt, max } from "drizzle-orm";
import { connect } from "../src/db/connect.ts";
import { usage } from "../src/db/schema.ts";
import { createModels } from "../src/models/client.ts";

if (process.env.MODEL_MODE) throw new Error("This check is live. Unset MODEL_MODE to run it.");

// Keeps OpenAI's own token counts from the last reply. src/models turns a missing
// count into 0, and this check must be able to tell the two apart.
let rawUsage: unknown;
const realFetch = globalThis.fetch;
globalThis.fetch = async (...args) => {
  const response = await realFetch(...args);
  rawUsage = await response.clone().json().then((body) => body.usage, () => undefined);
  return response;
};

const { client, db } = connect();
try {
  const models = createModels({ db });
  const context = { phase: "smoke", userId: null };
  const [before] = await db.select({ id: max(usage.id) }).from(usage);

  const question = "Answer yes or no only: is 2 + 2 = 4?";
  const askLuna = (content: string) =>
    models.chat(
      { model: "gpt-6-luna", reasoning_effort: "none", messages: [{ role: "user", content }] },
      context,
    );

  const short = await askLuna(question);
  console.log("short prompt, reply:", JSON.stringify(short.text));
  console.log("short prompt, tokens:", short.tokens);

  // Prompts of 1,024 tokens or more are written to the cache unless caching is off.
  const long = await askLuna("apple ".repeat(1100) + question);
  console.log("long prompt, reply:", JSON.stringify(long.text));
  console.log("long prompt, tokens:", long.tokens);
  console.log("long prompt, OpenAI's own counts:", rawUsage);

  const embedding = await models.embed(["test"], context);
  console.log("embedding:", embedding.vectors.map((v) => `${v.length} numbers`).join(", "));
  console.log("embedding tokens:", embedding.tokens);

  const rows = await db.select().from(usage).where(gt(usage.id, before?.id ?? 0)).orderBy(usage.id);
  console.log("usage rows written:");
  for (const row of rows) console.log({ ...row, costUsd: row.costUsd.toFixed(10) });
} finally {
  await client.end();
}
