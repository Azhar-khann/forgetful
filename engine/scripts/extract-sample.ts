// Live check of fact extraction on 10 chats of one development question: its two
// evidence chats and its first 8 others. Run twice, the second run makes no calls.
import { gt, max } from "drizzle-orm";
import { connect } from "../src/db/connect.ts";
import { usage } from "../src/db/schema.ts";
import { createExtractor } from "../src/extract/extract.ts";
import { createModels } from "../src/models/client.ts";
import { loadDevQuestion } from "./devQuestion.ts";

const EVIDENCE = ["answer_da72b1b4_1", "answer_da72b1b4_2"];

if (process.env.MODEL_MODE) throw new Error("This check is live. Unset MODEL_MODE to run it.");

const { chats } = loadDevQuestion("06db6396");
const isEvidence = (rawId: string) => EVIDENCE.includes(rawId);
const evidence = chats.filter((chat) => isEvidence(chat.rawId));
const others = chats.filter((chat) => !isEvidence(chat.rawId)).slice(0, 8);
const sample = [...evidence, ...others];
if (evidence.length !== 2 || sample.length !== 10) throw new Error("Expected 2 + 8 chats.");

const { client, db } = connect();
try {
  const extractor = createExtractor({ db, models: createModels({ db }) });
  console.log(`extractor version: ${extractor.version}`);

  const lastUsageId = async () =>
    (await db.select({ id: max(usage.id) }).from(usage))[0]?.id ?? 0;

  let totalCalls = 0;
  let totalCost = 0;
  let totalFacts = 0;
  for (const chat of sample) {
    const before = await lastUsageId();
    const facts = await extractor.extractFacts(chat.messages, chat.time, { userId: null });
    const rows = await db.select().from(usage).where(gt(usage.id, before));
    const cost = rows.reduce((total, row) => total + row.costUsd, 0);
    const tokens = rows.map((row) => `${row.inputTokens} in, ${row.outputTokens} out`);

    console.log(
      `\n${chat.label}${isEvidence(chat.rawId) ? " (evidence)" : ""}  ${chat.time}  ` +
        `${chat.messages.length} messages  ${facts.length} facts  ` +
        `calls: ${rows.length}  cost: $${cost.toFixed(6)}  ${tokens.join("; ")}`,
    );
    for (const fact of facts) console.log(`  [${fact.kind}] (${fact.messages}) ${fact.text}`);
    totalCalls += rows.length;
    totalCost += cost;
    totalFacts += facts.length;
  }

  console.log(`\ncalls: ${totalCalls}`);
  console.log(`facts: ${totalFacts}, ${totalFacts / sample.length} per chat`);
  console.log(`total cost: $${totalCost.toFixed(6)}`);
  console.log(`average cost per chat: $${(totalCost / sample.length).toFixed(6)}`);
} finally {
  await client.end();
}
