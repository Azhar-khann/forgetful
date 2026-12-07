import type OpenAI from "openai";
import type { TokenCounts } from "./prices.ts";

// A Chat Completions request as it is sent.
export type ChatParams = OpenAI.Chat.ChatCompletionCreateParamsNonStreaming;

// A Chat Completions request as a caller writes it: reasoning_effort must be set,
// and the prompt-caching settings are not the caller's to choose.
export type ChatRequest = Omit<
  ChatParams,
  "prompt_cache_key" | "prompt_cache_options" | "prompt_cache_retention"
> & {
  reasoning_effort: NonNullable<ChatParams["reasoning_effort"]>;
};

export interface ChatReply {
  text: string;
  // "stop" when the model finished by itself, "length" when it hit the token limit.
  finishReason: string;
  tokens: TokenCounts;
}

export interface EmbedReply {
  // One vector per text, in the same order.
  vectors: number[][];
  tokens: TokenCounts;
}

// What the call was for. Both values go into its usage row.
export interface CallContext {
  phase: string;
  userId: string | null;
}

// Where requests go: OpenAI, or the fake.
export interface Backend {
  chat(params: ChatParams): Promise<ChatReply>;
  embed(texts: string[]): Promise<EmbedReply>;
}

export const EMBEDDING_MODEL = "text-embedding-3-small";
export const EMBEDDING_SIZE = 1536;
