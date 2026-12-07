// The only code in engine/ that talks to OpenAI (spec sections 5 and 13).
import OpenAI from "openai";
import type { Db } from "../db/connect.ts";
import { requireEnv } from "../env.ts";
import { fakeModel } from "./fake.ts";
import { costUsd, NO_TOKENS, priceOf, type TokenCounts } from "./prices.ts";
import {
  type Backend,
  type CallContext,
  type ChatParams,
  type ChatReply,
  type ChatRequest,
  EMBEDDING_MODEL,
  EMBEDDING_SIZE,
  type EmbedReply,
} from "./types.ts";
import { ENGINE_CAP_USD, recordUsage, refuseAtCap } from "./usage.ts";

// capUsd is for tests. Real runs leave it out and get ENGINE_CAP_USD.
export function createModels({ db, capUsd = ENGINE_CAP_USD }: { db: Db; capUsd?: number }) {
  const backend = chooseBackend();

  async function call<Reply extends { tokens: TokenCounts }>(
    model: string,
    { phase, userId }: CallContext,
    send: () => Promise<Reply>,
  ): Promise<Reply> {
    await refuseAtCap(db, capUsd);

    const startedAt = performance.now();
    const reply = await send();
    const durationMs = Math.round(performance.now() - startedAt);

    await recordUsage(db, {
      userId,
      phase,
      model,
      inputTokens: reply.tokens.input,
      outputTokens: reply.tokens.output,
      reasoningTokens: reply.tokens.reasoning,
      costUsd: costUsd(model, reply.tokens),
      durationMs,
    });
    return reply;
  }

  return {
    async chat(request: ChatRequest, context: CallContext): Promise<ChatReply> {
      if (priceOf(request.model).output === undefined) {
        throw new Error(`Refused: "${request.model}" is not a chat model.`);
      }
      // The type already requires this. The check also covers callers that get
      // round the type, because Luna silently uses medium when it is missing.
      if (!request.reasoning_effort) {
        throw new Error("Refused: the request does not set reasoning_effort.");
      }
      const params = withoutPromptCaching(request);
      return call(request.model, context, () => backend.chat(params));
    },

    async embed(texts: string[], context: CallContext): Promise<EmbedReply> {
      // OpenAI rejects an empty list, so there is no call to make.
      if (texts.length === 0) {
        return { vectors: [], tokens: NO_TOKENS };
      }
      const reply = await call(EMBEDDING_MODEL, context, () => backend.embed(texts));
      if (
        reply.vectors.length !== texts.length ||
        reply.vectors.some((vector) => vector.length !== EMBEDDING_SIZE)
      ) {
        throw new Error(`Expected ${texts.length} vectors of ${EMBEDDING_SIZE} numbers.`);
      }
      return reply;
    },
  };
}

export type Models = ReturnType<typeof createModels>;

// Our prompts almost never repeat, so writing them to the prompt cache would cost
// 25% more on input and save nothing (spec section 13). In explicit mode, a request
// with no cache breakpoints does not use the cache at all.
function withoutPromptCaching(request: ChatRequest): ChatParams {
  const hasBreakpoint = request.messages.some(
    ({ content }) =>
      Array.isArray(content) && content.some((part) => "prompt_cache_breakpoint" in part),
  );
  if (hasBreakpoint) {
    throw new Error("Refused: a message sets prompt_cache_breakpoint, but prompt caching is off.");
  }
  return { ...request, prompt_cache_options: { mode: "explicit" } };
}

// Anything other than "fake" or nothing is an error, so that a spelling mistake
// cannot turn a fake run into a paid one.
function chooseBackend(): Backend {
  const mode = process.env.MODEL_MODE;
  if (mode === "fake") return fakeModel;
  if (mode) throw new Error(`MODEL_MODE is "${mode}". Use "fake", or leave it unset.`);
  return openAiBackend();
}

function openAiBackend(): Backend {
  // The package retries rate limits, server errors and lost connections, but not a
  // rejected request (400). Nothing else in engine/ retries.
  const openai = new OpenAI({ apiKey: requireEnv("OPENAI_API_KEY"), maxRetries: 3 });

  return {
    async chat(params) {
      const { choices, usage } = await openai.chat.completions.create(params);
      if (!usage) throw new Error("OpenAI's reply has no token counts.");
      return {
        text: choices[0]?.message.content ?? "",
        tokens: {
          input: usage.prompt_tokens,
          cached: usage.prompt_tokens_details?.cached_tokens ?? 0,
          cacheWrite: usage.prompt_tokens_details?.cache_write_tokens ?? 0,
          output: usage.completion_tokens,
          reasoning: usage.completion_tokens_details?.reasoning_tokens ?? 0,
        },
      };
    },

    async embed(texts) {
      const { data, usage } = await openai.embeddings.create({
        model: EMBEDDING_MODEL,
        input: texts,
        encoding_format: "float",
      });
      return {
        vectors: data.sort((a, b) => a.index - b.index).map((item) => item.embedding),
        tokens: { ...NO_TOKENS, input: usage.prompt_tokens },
      };
    },
  };
}
