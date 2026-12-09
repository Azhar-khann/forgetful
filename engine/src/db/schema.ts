// The six tables from docs/02-spec.md section 5.
import { sql } from "drizzle-orm";
import {
  date,
  doublePrecision,
  index,
  integer,
  jsonb,
  numeric,
  pgEnum,
  pgTable,
  primaryKey,
  text,
  timestamp,
  unique,
  vector,
} from "drizzle-orm/pg-core";
import type { MemoryConfig } from "../rules/config.ts";
import type { NoteLabel } from "../rules/consolidation.ts";

export const noteKind = pgEnum("note_kind", [
  "user_fact",
  "preference",
  "event",
  "assistant_info",
  "other",
]);

export const noteStatus = pgEnum("note_status", [
  "active",
  "faded",
  "merged",
  "superseded",
  "removed",
]);

export const noteEvent = pgEnum("note_event", [
  "created",
  "reinforced",
  "faded",
  "merged",
  "superseded",
  "removed",
  "retrieved",
]);

// Simulated time. The dataset's times have no time zone, so the column has none
// and the value stays a string: a JavaScript Date would attach a zone to it.
const simulatedTime = (name: string) =>
  timestamp(name, { withTimezone: false, mode: "string" });

const id = () => integer("id").primaryKey().generatedAlwaysAsIdentity();

const userId = () =>
  text("user_id")
    .notNull()
    .references(() => memUsers.id, { onDelete: "cascade" });

// One memory: one question in one version, for example q_e47becba__decay.
export const memUsers = pgTable("mem_users", {
  id: text("id").primaryKey(),
  config: jsonb("config").$type<MemoryConfig>().notNull(),
  // Empty until the first session arrives.
  simTime: simulatedTime("sim_time"),
});

// Every session received, for audit.
export const sessions = pgTable(
  "sessions",
  {
    id: id(),
    userId: userId(),
    sessionLabel: text("session_label").notNull(),
    timestamp: simulatedTime("timestamp").notNull(),
    turns: jsonb("turns").notNull(),
  },
  (t) => [unique("sessions_user_id_session_label_unique").on(t.userId, t.sessionLabel)],
);

// Cache of extracted facts. It belongs to no user, so it survives deleting a memory.
// The key includes the day, because the facts contain dates and the same chat has
// different dates in different questions (spec section 6).
export const extractions = pgTable(
  "extractions",
  {
    sessionHash: text("session_hash").notNull(),
    chatDate: date("chat_date", { mode: "string" }).notNull(),
    extractorVersion: text("extractor_version").notNull(),
    facts: jsonb("facts").notNull(),
    inputTokens: integer("input_tokens").notNull(),
    outputTokens: integer("output_tokens").notNull(),
  },
  (t) => [primaryKey({ columns: [t.sessionHash, t.chatDate, t.extractorVersion] })],
);

// The memory itself. There is no vector index on purpose (spec section 5).
export const notes = pgTable(
  "notes",
  {
    id: id(),
    userId: userId(),
    text: text("text").notNull(),
    kind: noteKind("kind").notNull(),
    embedding: vector("embedding", { dimensions: 1536 }).notNull(),
    strength: doublePrecision("strength").notNull().default(1.0),
    createdAt: simulatedTime("created_at").notNull(),
    lastTouchedAt: simulatedTime("last_touched_at").notNull(),
    status: noteStatus("status").notNull().default("active"),
    // Note ids, but not foreign keys: without an index on each, deleting a memory
    // would scan this whole table twice for every note it deletes.
    mergedInto: integer("merged_into"),
    supersededBy: integer("superseded_by"),
    sourceSessions: text("source_sessions").array().notNull(),
    // Session label and message number, for example "s20:3".
    sourceMessages: text("source_messages").array().notNull().default(sql`'{}'::text[]`),
    // Empty until consolidation has labelled the note against its candidates, which happens
    // once, at the end of its day (spec section 8.3). Then every label it got, maybe none.
    labels: jsonb("labels").$type<NoteLabel[]>(),
  },
  (t) => [index("notes_user_id_status_idx").on(t.userId, t.status)],
);

// Log of everything that happens to a note.
export const noteEvents = pgTable(
  "note_events",
  {
    id: id(),
    noteId: integer("note_id")
      .notNull()
      .references(() => notes.id, { onDelete: "cascade" }),
    simTime: simulatedTime("sim_time").notNull(),
    event: noteEvent("event").notNull(),
    details: jsonb("details").notNull().default(sql`'{}'::jsonb`),
  },
  (t) => [index("note_events_note_id_idx").on(t.noteId)],
);

// One row per model call. user_id is plain text with no foreign key, so the
// record of what was spent survives deleting a memory.
export const usage = pgTable("usage", {
  id: id(),
  userId: text("user_id"),
  phase: text("phase").notNull(),
  model: text("model").notNull(),
  inputTokens: integer("input_tokens").notNull(),
  outputTokens: integer("output_tokens").notNull(),
  reasoningTokens: integer("reasoning_tokens").notNull(),
  costUsd: numeric("cost_usd", { precision: 14, scale: 10, mode: "number" }).notNull(),
  durationMs: integer("duration_ms").notNull(),
  // The real time of the call. Every other time in this file is simulated.
  calledAt: timestamp("called_at", { withTimezone: true }).notNull().defaultNow(),
});
