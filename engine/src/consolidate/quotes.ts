// The quote check of a labelling answer (spec section 8.3, step 2, decided 9 December 2026).
// Each listed pair carries a quote from each of its two notes, so that a pair the model named
// by the wrong number can be caught: the numbers alone cannot tell.
import type { NoteText } from "../rules/candidates.ts";

export const MIN_WORDS = 4;

const LETTER_OR_DIGIT = /[\p{L}\p{N}]/u;

// Quotes and notes are compared after evening out spaces, letter case, and the kinds of
// quotation marks and dashes.
export function evenOut(text: string): string {
  return text
    .toLowerCase()
    .replace(/[‘’‚‛‹›]/g, "'")
    .replace(/[“”„‟«»]/g, '"')
    .replace(/[‐‑‒–—―−]/g, "-")
    .replace(/\s+/g, " ")
    .trim();
}

// Whether the evened-out quote is in the evened-out text as whole words: "he said" is not in
// "she said".
function containsWords(text: string, quote: string): boolean {
  const isWord = (char: string | undefined) => char !== undefined && LETTER_OR_DIGIT.test(char);
  for (let at = text.indexOf(quote); at >= 0; at = text.indexOf(quote, at + 1)) {
    const cutsStart = isWord(quote[0]) && isWord(text[at - 1]);
    const cutsEnd = isWord(quote.at(-1)) && isWord(text[at + quote.length]);
    if (!cutsStart && !cutsEnd) return true;
  }
  return false;
}

// What is wrong with a quote that should name exactly one note of the call, or null if
// nothing: it must be at least 4 words copied from that note, and in no other note.
export function quoteProblem(
  quote: string,
  noteId: number,
  callNotes: NoteText[],
  whose: string,
): string | null {
  const evened = evenOut(quote);
  const words = evened.split(" ").filter((word) => LETTER_OR_DIGIT.test(word));
  if (words.length < MIN_WORDS) return `${whose} quote has fewer than ${MIN_WORDS} words`;
  const holding = callNotes.filter(({ text }) => containsWords(evenOut(text), evened));
  if (!holding.some(({ id }) => id === noteId)) return `${whose} quote is not in note ${noteId}`;
  const other = holding.find(({ id }) => id !== noteId);
  if (other) return `${whose} quote is also in note ${other.id}`;
  return null;
}
