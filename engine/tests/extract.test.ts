import { afterAll, beforeAll, beforeEach, describe, expect, test } from "vitest";
import { connect } from "../src/db/connect.ts";
import { extractions, usage } from "../src/db/schema.ts";
import { createExtractor } from "../src/extract/extract.ts";
import { INSTRUCTIONS } from "../src/extract/prompt.ts";
import { chatHash, type Fact, type Message } from "../src/extract/request.ts";
import { createModels } from "../src/models/client.ts";
import { fakeModel } from "../src/models/fake.ts";
import { prepareTestDatabase } from "./testDb.ts";

let connection: ReturnType<typeof connect>;

beforeAll(async () => {
  connection = connect(await prepareTestDatabase());
}, 60_000);

afterAll(async () => {
  await connection?.client.end();
});

beforeEach(async () => {
  await connection.db.delete(extractions);
  await connection.db.delete(usage);
  fakeModel.reset();
});

const chat: Message[] = [
  { role: "user", content: "I moved to Dubai. Any advice?" },
  { role: "assistant", content: "Welcome! Get an Emirates ID first." },
];
const facts: Fact[] = [
  { text: "On 2023-10-09 the user said they moved to Dubai.", kind: "user_fact", intent: "update" },
];
const otherFacts: Fact[] = [
  { text: "On 2023-10-10 the user said they moved to Dubai.", kind: "user_fact", intent: "update" },
];
const memory = { userId: "q_one__plain" };

const addFacts = (reply: Fact[]) =>
  fakeModel.addReply(JSON.stringify({ facts: reply }), { input: 900, output: 60 });

const extractor = (instructions?: string) => {
  const models = createModels({ db: connection.db });
  return createExtractor({ db: connection.db, models, instructions });
};
const rows = () => connection.db.select().from(extractions);

describe("the cache", () => {
  test("the same chat on the same day makes one call and one row", async () => {
    addFacts(facts);
    const { version, extractFacts } = extractor();

    expect(await extractFacts(chat, "2023-10-09T07:00:00", memory)).toEqual(facts);
    expect(await extractFacts(chat, "2023-10-09T07:00:00", memory)).toEqual(facts);

    expect(fakeModel.sent).toHaveLength(1);
    expect(await rows()).toEqual([
      {
        sessionHash: chatHash(chat),
        chatDate: "2023-10-09",
        extractorVersion: version,
        facts,
        inputTokens: 900,
        outputTokens: 60,
      },
    ]);
  });

  test("an empty list of facts is cached too", async () => {
    addFacts([]);
    const { extractFacts } = extractor();
    expect(await extractFacts(chat, "2023-10-09T07:00:00", memory)).toEqual([]);
    expect(await extractFacts(chat, "2023-10-09T07:00:00", memory)).toEqual([]);
    expect(fakeModel.sent).toHaveLength(1);
  });

  test("two times on the same day make one call", async () => {
    addFacts(facts);
    const { extractFacts } = extractor();
    await extractFacts(chat, "2023-10-09T00:00:00", memory);
    expect(await extractFacts(chat, "2023-10-09T23:59:00", memory)).toEqual(facts);
    expect(fakeModel.sent).toHaveLength(1);
    expect(await rows()).toHaveLength(1);
  });

  test("two different days make two calls and two rows", async () => {
    addFacts(facts);
    addFacts(otherFacts);
    const { extractFacts } = extractor();
    expect(await extractFacts(chat, "2023-10-09T07:00:00", memory)).toEqual(facts);
    expect(await extractFacts(chat, "2023-10-10T07:00:00", memory)).toEqual(otherFacts);
    expect(fakeModel.sent).toHaveLength(2);
    expect(await rows()).toHaveLength(2);
  });

  test("two memories share one call", async () => {
    addFacts(facts);
    const { extractFacts } = extractor();
    await extractFacts(chat, "2023-10-09T07:00:00", { userId: "q_one__plain" });
    expect(await extractFacts(chat, "2023-10-09T07:00:00", { userId: "q_two__decay" })).toEqual(
      facts,
    );
    expect(fakeModel.sent).toHaveLength(1);
    expect(await rows()).toHaveLength(1);
  });

  test("changed instructions give a new version and a new call", async () => {
    addFacts(facts);
    addFacts(otherFacts);
    const before = extractor();
    const after = extractor(`${INSTRUCTIONS} `);
    expect(before.version).toMatch(/^[0-9a-f]{12}$/);
    expect(after.version).not.toBe(before.version);

    await before.extractFacts(chat, "2023-10-09T07:00:00", memory);
    expect(await after.extractFacts(chat, "2023-10-09T07:00:00", memory)).toEqual(otherFacts);
    expect(fakeModel.sent).toHaveLength(2);
    expect(await rows()).toHaveLength(2);
  });

  test("two saves at once keep the first, and both get its facts", async () => {
    addFacts(facts);
    addFacts(otherFacts);
    const { extractFacts } = extractor();
    const [first, second] = await Promise.all([
      extractFacts(chat, "2023-10-09T07:00:00", memory),
      extractFacts(chat, "2023-10-09T07:00:00", memory),
    ]);
    expect(second).toEqual(first);
    expect((await rows()).map((row) => row.facts)).toEqual([first]);
  });
});

describe("an answer that cannot be used throws, and nothing is saved", () => {
  const fact = facts[0]!;
  test.each([
    ["text that is not JSON", "Here are the facts:"],
    ["an empty answer", ""],
    ["a list without facts", JSON.stringify([fact])],
    ["an extra field beside facts", JSON.stringify({ facts, note: "x" })],
    ["facts that are not a list", JSON.stringify({ facts: fact })],
    ["an unknown kind", JSON.stringify({ facts: [{ ...fact, kind: "user fact" }] })],
    ["an unknown intent", JSON.stringify({ facts: [{ ...fact, intent: "delete" }] })],
    ["an empty text", JSON.stringify({ facts: [{ ...fact, text: " " }] })],
    ["a missing field", JSON.stringify({ facts: [{ text: fact.text, kind: fact.kind }] })],
    ["an extra field", JSON.stringify({ facts: [{ ...fact, date: "2023-10-09" }] })],
    ["one bad fact among good ones", JSON.stringify({ facts: [fact, null] })],
  ])("%s", async (_, text) => {
    fakeModel.addReply(text);
    await expect(
      extractor().extractFacts(chat, "2023-10-09T07:00:00", memory),
    ).rejects.toThrow("Extraction returned");
    expect(await rows()).toEqual([]);
  });

  test("an answer that stopped at the token limit", async () => {
    // Even when what arrived happens to be valid.
    fakeModel.addReply(JSON.stringify({ facts }), { output: 4000 }, "length");
    await expect(
      extractor().extractFacts(chat, "2023-10-09T07:00:00", memory),
    ).rejects.toThrow('the model stopped with "length"');
    expect(await rows()).toEqual([]);
    // The call was still paid for, so it is still recorded.
    expect(await connection.db.$count(usage)).toBe(1);
  });
});

describe("the request", () => {
  test("has the required settings, the day and weekday, and no time of day", async () => {
    addFacts(facts);
    await extractor().extractFacts(chat, "2023-10-09T07:43:00", memory);

    expect(fakeModel.sent).toMatchObject([
      {
        chat: {
          model: "gpt-6-luna",
          reasoning_effort: "none",
          max_completion_tokens: 4000,
          response_format: { type: "json_schema", json_schema: { strict: true } },
        },
      },
    ]);
    const sent = JSON.stringify(fakeModel.sent);
    expect(sent).toContain("2023-10-09, Monday");
    expect(sent).toContain("I moved to Dubai. Any advice?");
    expect(sent).not.toContain("07:43");
    expect(await connection.db.select().from(usage)).toMatchObject([
      { phase: "extract", userId: "q_one__plain" },
    ]);
  });
});

describe("the fingerprint", () => {
  test("is the same as chat_hash in eval/profile/profile_data.py", () => {
    const sample = [
      {
        role: "user",
        content: 'I moved to Zürich "last" Saturday 🚲\n\tIs C:\\tmp <|endoftext|> ok?',
        has_answer: true, // ignored by both
      },
      { role: "assistant", content: "Yes\u2028\u007f\u0001 – enjoy!" },
      { role: "user", content: "" },
    ];
    // Computed once in Python from the same three messages.
    expect(chatHash(sample)).toBe(
      "950d6e76f7ecf00d408c276ac3fb29b94b59882d0e1e5e80f598ca1354a2360f",
    );
  });
});
