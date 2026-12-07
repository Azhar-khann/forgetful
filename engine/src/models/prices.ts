// Dollars per 1M tokens, from OpenAI's model pages, checked 6 December 2026
// (the cache-write price on 7 December).
interface Price {
  input: number;
  cachedInput?: number;
  cacheWrite?: number;
  output?: number;
}

const PRICES: Record<string, Price> = {
  "gpt-6-luna": { input: 0.1, cachedInput: 0.01, cacheWrite: 0.125, output: 0.5 },
  "text-embedding-3-small": { input: 0.02 },
};

export interface TokenCounts {
  // All input tokens, including those read from the prompt cache and written to it.
  input: number;
  cached: number;
  cacheWrite: number;
  // All output tokens, including the reasoning ones.
  output: number;
  reasoning: number;
}

export const NO_TOKENS: TokenCounts = {
  input: 0,
  cached: 0,
  cacheWrite: 0,
  output: 0,
  reasoning: 0,
};

// Refuses a model that is not in the table.
export function priceOf(model: string): Price {
  const price = Object.hasOwn(PRICES, model) ? PRICES[model] : undefined;
  if (!price) {
    const known = Object.keys(PRICES).join(", ");
    throw new Error(`Refused: "${model}" is not in the price table. Known models: ${known}.`);
  }
  return price;
}

// Reasoning tokens are already part of the output tokens, so they are not added again.
export function costUsd(model: string, tokens: TokenCounts): number {
  const price = priceOf(model);
  const perMillion =
    (tokens.input - tokens.cached - tokens.cacheWrite) * price.input +
    tokens.cached * (price.cachedInput ?? price.input) +
    tokens.cacheWrite * (price.cacheWrite ?? price.input) +
    tokens.output * (price.output ?? 0);
  return perMillion / 1_000_000;
}
