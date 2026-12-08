// Reinforcement (spec section 8.2): a chat strengthens the notes its messages find, and the
// notes its facts repeat. It never adds or removes a note, and never changes a status.
//
// Both kinds of touch must be applied before the chat's own notes are saved. That is what
// keeps a chat from strengthening its own notes: times cannot, because two chats can have
// exactly the same one.
import { eq } from "drizzle-orm";
import type { Tx } from "../db/connect.ts";
import { noteEvents, notes } from "../db/schema.ts";
import type { Message } from "../extract/request.ts";
import { compareNotes, rankNotes } from "../search/rank.ts";
import type { Memory } from "./clock.ts";

// The embedding model takes at most 8,191 tokens, and a token is never shorter than a byte.
const MAX_BYTES = 8000;

interface UserMessage {
  // Its position in the chat, from 1, as in a note's source_messages.
  number: number;
  text: string;
}

// The chat's messages that are searched with: the user's, without the empty ones.
export function messagesToSearch(chat: Message[]): UserMessage[] {
  return chat
    .map(({ role, content }, i) => ({ role, number: i + 1, text: cutToBytes(content, MAX_BYTES) }))
    .filter(({ role, text }) => role === "user" && text !== "")
    .map(({ number, text }) => ({ number, text }));
}

// The start of the text, at most this long in UTF-8, without breaking a character.
export function cutToBytes(text: string, max: number): string {
  const bytes = Buffer.from(text, "utf8");
  if (bytes.length <= max) return text;
  let end = max;
  // Every byte of a character except its first looks like 10xxxxxx.
  while ((bytes[end]! & 0b1100_0000) === 0b1000_0000) end--;
  return bytes.subarray(0, end).toString("utf8");
}

// "Found by search": each message is searched with, one after the other as in a live chat,
// and strengthens the notes it finds. So a message's ranking already counts the touches of
// the messages before it.
//
// A note has to be similar enough to the message first. Without that, a strong note is found
// by messages it has nothing to do with, gets stronger, and is found again (spec section 8.2).
export async function touchFound(
  tx: Tx,
  memory: Memory,
  time: string,
  messages: { number: number; vector: number[] }[],
): Promise<void> {
  const { reinforcement } = memory.config;
  if (!reinforcement) return;

  for (const { number, vector } of messages) {
    const found = await rankNotes(tx, {
      memory,
      vector,
      time,
      limit: reinforcement.search_top,
      minSimilarity: reinforcement.search_min_similarity,
    });
    for (const note of found) {
      const strength = await touch(tx, memory, note, reinforcement.search_boost, time);
      const { similarity, score } = note;
      await logTouch(tx, note.id, time, {
        by: "search",
        message: number,
        similarity,
        score,
        ...strength,
      });
    }
  }
}

export interface Repeat {
  noteId: number;
  // The position of the new fact most similar to it.
  fact: number;
  similarity: number;
  before: number;
  after: number;
}

// "Mentioned again": each note that the chat's facts repeat is strengthened once, however
// many of them repeat it. The touches are logged later, by logRepeats, because the log names
// the new note, which is not saved yet.
export async function touchRepeated(
  tx: Tx,
  memory: Memory,
  time: string,
  factVectors: number[][],
): Promise<Repeat[]> {
  const { reinforcement } = memory.config;
  if (!reinforcement) return [];

  const closest = new Map<number, { effective: number; fact: number; similarity: number }>();
  for (const [fact, vector] of factVectors.entries()) {
    for (const { id, effective, similarity } of await compareNotes(tx, { memory, vector, time })) {
      if (similarity < reinforcement.same_fact_threshold) continue;
      const best = closest.get(id);
      if (!best || similarity > best.similarity) closest.set(id, { effective, fact, similarity });
    }
  }

  const repeats: Repeat[] = [];
  for (const [id, { effective, fact, similarity }] of closest) {
    const strength = await touch(tx, memory, { id, effective }, reinforcement.repeat_boost, time);
    repeats.push({ noteId: id, fact, similarity, ...strength });
  }
  return repeats;
}

// newNotes holds the ids of the chat's new notes, in the order of its facts.
export async function logRepeats(
  tx: Tx,
  time: string,
  repeats: Repeat[],
  newNotes: number[],
): Promise<void> {
  for (const { noteId, fact, similarity, before, after } of repeats) {
    const newNote = newNotes[fact]!;
    await logTouch(tx, noteId, time, { by: "repeat", new_note: newNote, similarity, before, after });
  }
}

// Adds the boost to what is left of the note's strength, and restarts its decay from now.
// Adding it to the stored strength instead would let one touch make an old note as good as
// new (spec section 8.2).
async function touch(
  tx: Tx,
  memory: Memory,
  { id, effective }: { id: number; effective: number },
  boost: number,
  time: string,
): Promise<{ before: number; after: number }> {
  const after = Math.min(memory.config.reinforcement!.strength_cap, effective + boost);
  await tx.update(notes).set({ strength: after, lastTouchedAt: time }).where(eq(notes.id, id));
  return { before: effective, after };
}

async function logTouch(tx: Tx, noteId: number, time: string, details: object): Promise<void> {
  await tx.insert(noteEvents).values({ noteId, simTime: time, event: "reinforced", details });
}
