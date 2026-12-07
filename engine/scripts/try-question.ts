// Hand check of the routes, with the server running (npm run start): saves 3 chats of one
// development question, then searches with the question.
import { and, eq, gt, max } from "drizzle-orm";
import { connect } from "../src/db/connect.ts";
import { usage } from "../src/db/schema.ts";
import { optionalEnv } from "../src/env.ts";
import { loadDevQuestion } from "./devQuestion.ts";

const MEMORY = "q_06db6396__plain";
const EVIDENCE = ["answer_da72b1b4_1", "answer_da72b1b4_2"];
const SEARCH_TIME = "2023-11-08T18:57:00";

const server = `http://127.0.0.1:${optionalEnv("PORT") ?? 3000}`;

async function call(method: string, path: string, body?: unknown) {
  const response = await fetch(server + path, {
    method,
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  const text = await response.text();
  if (!response.ok) throw new Error(`${method} ${path}: ${response.status} ${text}`);
  return text === "" ? undefined : JSON.parse(text);
}

const { question, chats } = loadDevQuestion("06db6396");
const chosen = chats.filter((chat, i) => i === 0 || EVIDENCE.includes(chat.rawId));
if (chosen.length !== 3) throw new Error("Expected 3 chats.");

const { client, db } = connect();
try {
  const [before] = await db.select({ id: max(usage.id) }).from(usage);

  await call("POST", "/users", { id: MEMORY, config: {} });
  console.log(`created ${MEMORY}`);
  try {
    for (const { label, time, messages } of chosen) {
      const saved = await call("POST", `/users/${MEMORY}/sessions`, {
        label,
        timestamp: time,
        turns: messages,
      });
      console.log(`saved ${label}, ${time}: ${saved.notes_created} notes`);
    }

    const { notes } = await call("POST", `/users/${MEMORY}/search`, {
      query: question,
      time: SEARCH_TIME,
    });
    console.log(`\nsearched at ${SEARCH_TIME}: "${question}"`);
    console.log(`${notes.length} notes returned; the top 5:`);
    for (const note of notes.slice(0, 5)) {
      const from = `${note.source_sessions.join(", ")}, ${note.created_at}`;
      console.log(`  ${note.similarity.toFixed(4)}  [${from}]  ${note.text}`);
    }

    const extractCalls = await db.$count(
      usage,
      and(gt(usage.id, before?.id ?? 0), eq(usage.phase, "extract")),
    );
    console.log(`\nextraction calls: ${extractCalls}`);
  } finally {
    await call("DELETE", `/users/${MEMORY}`);
    console.log(`deleted ${MEMORY}`);
  }
} finally {
  await client.end();
}
