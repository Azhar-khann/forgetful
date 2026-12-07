import { afterAll, beforeAll, beforeEach, describe, expect, test, vi } from "vitest";
import { connect } from "../src/db/connect.ts";
import { usage } from "../src/db/schema.ts";
import { createModels } from "../src/models/client.ts";
import { fakeModel } from "../src/models/fake.ts";
import type { ChatRequest } from "../src/models/types.ts";
import { ENGINE_CAP_USD } from "../src/models/usage.ts";
import { prepareTestDatabase } from "./testDb.ts";

let connection: ReturnType<typeof connect>;

beforeAll(async () => {
  connection = connect(await prepareTestDatabase());
}, 60_000);

afterAll(async () => {
  await connection?.client.end();
});

beforeEach(async () => {
  await connection.db.delete(usage);
  fakeModel.reset();
});

const context = { phase: "extract", userId: "q_test__plain" };

const request: ChatRequest = {
  model: "gpt-6-luna",
  reasoning_effort: "none",
  messages: [{ role: "user", content: "Hello" }],
};

const models = (capUsd?: number) => createModels({ db: connection.db, capUsd });
const usageRows = () => connection.db.select().from(usage);

async function expectNothingSentOrWritten() {
  expect(fakeModel.sent).toEqual([]);
  expect(await usageRows()).toEqual([]);
}

describe("usage rows", () => {
  test("one chat call writes one row with the right cost", async () => {
    fakeModel.addReply("Hi", { input: 1000, cached: 400, output: 200, reasoning: 50 });

    const reply = await models().chat(request, context);

    expect(reply.text).toBe("Hi");
    expect(await usageRows()).toEqual([
      {
        id: expect.any(Number),
        userId: "q_test__plain",
        phase: "extract",
        model: "gpt-6-luna",
        inputTokens: 1000,
        outputTokens: 200,
        reasoningTokens: 50,
        // (600 × $0.10 + 400 × $0.01 + 200 × $0.50) per million
        costUsd: 0.000164,
        durationMs: expect.any(Number),
        calledAt: expect.any(Date),
      },
    ]);
  });

  test("cache-write tokens are charged at their own price", async () => {
    fakeModel.addReply("Hi", { input: 1000, cached: 200, cacheWrite: 300, output: 100 });

    await models().chat(request, context);

    // (500 × $0.10 + 200 × $0.01 + 300 × $0.125 + 100 × $0.50) per million
    expect(await usageRows()).toMatchObject([{ inputTokens: 1000, costUsd: 0.0001395 }]);
  });

  test("one embed call writes one row with the right cost", async () => {
    // 40 and 20 characters: 10 + 5 fake tokens.
    await models().embed(["a".repeat(40), "b".repeat(20)], { phase: "embed", userId: null });

    expect(await usageRows()).toMatchObject([
      {
        userId: null,
        phase: "embed",
        model: "text-embedding-3-small",
        inputTokens: 15,
        outputTokens: 0,
        reasoningTokens: 0,
        costUsd: 0.0000003, // 15 × $0.02 per million
      },
    ]);
  });
});

describe("spending cap", () => {
  // 200 output tokens at $0.50 per million.
  const addPaidReply = () => fakeModel.addReply("Hi", { output: 200 });

  test("calls work until the total reaches the cap, then are refused", async () => {
    const capped = models(0.0002);
    for (let i = 0; i < 4; i++) addPaidReply();

    await capped.chat(request, context);
    await capped.chat(request, context);

    const refusal = "the spending cap is $0.0002 and $0.0002 is already spent";
    await expect(capped.chat(request, context)).rejects.toThrow(refusal);
    await expect(capped.embed(["test"], context)).rejects.toThrow(refusal);
    expect(fakeModel.sent).toHaveLength(2);
    expect(await usageRows()).toHaveLength(2);

    // The refusals came from the cap: with the real cap, the same call works.
    await models().chat(request, context);
    expect(await usageRows()).toHaveLength(3);
  });

  test("is $75 when no other cap is given", async () => {
    expect(ENGINE_CAP_USD).toBe(75);
    await connection.db.insert(usage).values({
      phase: "extract",
      model: "gpt-6-luna",
      inputTokens: 0,
      outputTokens: 0,
      reasoningTokens: 0,
      costUsd: 75,
      durationMs: 0,
    });
    addPaidReply();

    await expect(models().chat(request, context)).rejects.toThrow("the spending cap is $75");
    expect(fakeModel.sent).toEqual([]);
  });
});

describe("prompt caching", () => {
  test("is turned off in every chat request", async () => {
    fakeModel.addReply("Hi");
    await models().chat(request, context);
    expect(fakeModel.sent).toEqual([
      { chat: { ...request, prompt_cache_options: { mode: "explicit" } } },
    ]);
  });

  test("cannot be turned on by the caller's settings", async () => {
    fakeModel.addReply("Hi");
    const override = { ...request, prompt_cache_options: { mode: "implicit" } };
    await models().chat(override as ChatRequest, context);
    expect(fakeModel.sent).toMatchObject([
      { chat: { prompt_cache_options: { mode: "explicit" } } },
    ]);
  });

  test("cannot be turned on by a breakpoint in a message", async () => {
    fakeModel.addReply("Hi");
    const part = { type: "text", text: "Hello", prompt_cache_breakpoint: { mode: "explicit" } };
    const override = { ...request, messages: [{ role: "user", content: [part] }] };
    await expect(models().chat(override as ChatRequest, context)).rejects.toThrow(
      "prompt caching is off",
    );
    await expectNothingSentOrWritten();
  });
});

describe("refused before anything is sent", () => {
  test("a chat request without reasoning_effort", async () => {
    fakeModel.addReply("Hi");
    const { reasoning_effort, ...incomplete } = request;
    await expect(models().chat(incomplete as ChatRequest, context)).rejects.toThrow(
      "does not set reasoning_effort",
    );
    await expectNothingSentOrWritten();
  });

  test.each(["gpt-6-unknown", "toString"])("an unknown model: %s", async (model) => {
    fakeModel.addReply("Hi");
    await expect(models().chat({ ...request, model }, context)).rejects.toThrow(
      "is not in the price table",
    );
    await expectNothingSentOrWritten();
  });

  test("a misspelt MODEL_MODE, which could otherwise cost money", () => {
    vi.stubEnv("MODEL_MODE", "Fake");
    expect(() => models()).toThrow('MODEL_MODE is "Fake"');
    vi.unstubAllEnvs();
  });
});

describe("embed", () => {
  test("returns 1,536 numbers of length 1 for each text", async () => {
    const { vectors } = await models().embed(["one", "two"], context);
    expect(vectors).toHaveLength(2);
    for (const vector of vectors) {
      expect(vector).toHaveLength(1536);
      expect(Math.hypot(...vector)).toBeCloseTo(1, 10);
    }
  });

  test("gives the same text the same vector, and other text another", async () => {
    const first = await models().embed(["one", "two"], context);
    const second = await models().embed(["one"], context);
    expect(second.vectors[0]).toEqual(first.vectors[0]);
    expect(first.vectors[1]).not.toEqual(first.vectors[0]);
  });

  test("makes no call for an empty list", async () => {
    expect((await models().embed([], context)).vectors).toEqual([]);
    await expectNothingSentOrWritten();
  });
});
