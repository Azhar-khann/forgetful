// Fake mode (MODEL_MODE=fake): no network, the same result every time.
import { createHash } from "node:crypto";
import { NO_TOKENS } from "./prices.ts";
import { type Backend, type ChatParams, type ChatReply, EMBEDDING_SIZE } from "./types.ts";

type ReplyTo = (request: ChatParams) => string;

class FakeModel implements Backend {
  // Everything that would have gone to OpenAI, so a test can check that nothing did.
  readonly sent: Array<{ chat: ChatParams } | { embed: string[] }> = [];
  readonly #replies: Array<{ text: string | ReplyTo } & Omit<ChatReply, "text">> = [];
  readonly #vectors = new Map<string, number[]>();

  reset(): void {
    this.sent.length = 0;
    this.#replies.length = 0;
    this.#vectors.clear();
  }

  // Sets a text's vector. Any other text gets numbers from its hash.
  setVector(text: string, vector: number[]): void {
    this.#vectors.set(text, vector);
  }

  // Sets the next chat reply. Replies are used in the order they were set. The text may be
  // written from the request it answers. Token counts that are left out are 0.
  addReply(
    text: string | ReplyTo,
    tokens: Partial<ChatReply["tokens"]> = {},
    finishReason: "stop" | "length" = "stop",
  ): void {
    this.#replies.push({ text, finishReason, tokens: { ...NO_TOKENS, ...tokens } });
  }

  async chat(params: ChatParams): Promise<ChatReply> {
    this.sent.push({ chat: params });
    const reply = this.#replies.shift();
    if (!reply) throw new Error("Fake mode: no reply is set for this call. Use addReply().");
    const { text } = reply;
    return { ...reply, text: typeof text === "string" ? text : text(params) };
  }

  async embed(texts: string[]) {
    this.sent.push({ embed: texts });
    // Roughly 4 characters to a token.
    const input = texts.reduce((total, text) => total + Math.ceil(text.length / 4), 0);
    const vectors = texts.map((text) => this.#vectors.get(text) ?? fakeVector(text));
    return { vectors, tokens: { ...NO_TOKENS, input } };
  }
}

export const fakeModel = new FakeModel();

// Numbers from a hash of the text, scaled to length 1.
function fakeVector(text: string): number[] {
  const bytes = createHash("shake256", { outputLength: EMBEDDING_SIZE * 4 }).update(text).digest();
  const numbers = Array.from({ length: EMBEDDING_SIZE }, (_, i) => bytes.readInt32LE(i * 4));
  const length = Math.hypot(...numbers);
  return numbers.map((number) => number / length);
}
