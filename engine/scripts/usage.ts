// Prints the memory service's calls, tokens and cost by phase, from a given time on:
//   npm run usage -- 2026-12-07T17:36:24Z
// A time without a zone is this computer's own time.
import { count, gte, sum } from "drizzle-orm";
import { connect } from "../src/db/connect.ts";
import { usage } from "../src/db/schema.ts";

const since = new Date(process.argv[2] ?? "");
if (Number.isNaN(since.getTime())) {
  console.error("Give a start time, for example: npm run usage -- 2026-12-07T17:36:24Z");
  process.exit(1);
}

const totals = {
  calls: count(),
  input: sum(usage.inputTokens).mapWith(Number),
  output: sum(usage.outputTokens).mapWith(Number),
  cost: sum(usage.costUsd).mapWith(Number),
};
const inRange = gte(usage.calledAt, since);

const { client, db } = connect();
try {
  const phases = await db
    .select({ phase: usage.phase, ...totals })
    .from(usage)
    .where(inRange)
    .groupBy(usage.phase)
    .orderBy(usage.phase);
  const [all] = await db.select(totals).from(usage).where(inRange);

  console.log(`Calls at or after ${since.toISOString()}`);
  printRow("phase", "calls", "input tokens", "output tokens", "cost");
  for (const row of [...phases, { phase: "total", ...all! }]) {
    const { phase, calls, input, output, cost } = row;
    const numbers = [calls, input ?? 0, output ?? 0].map((n) => n.toLocaleString("en-US"));
    printRow(phase, ...numbers, `$${(cost ?? 0).toFixed(6)}`);
  }
} finally {
  await client.end();
}

function printRow(phase: string, ...cells: string[]) {
  console.log(phase.padEnd(10) + cells.map((cell) => cell.padStart(16)).join(""));
}
