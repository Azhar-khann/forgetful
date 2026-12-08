// The memory service's routes (spec section 11).
import { eq } from "drizzle-orm";
import express, { type ErrorRequestHandler } from "express";
import { z } from "zod";
import type { Db } from "../db/connect.ts";
import { memUsers } from "../db/schema.ts";
import { createExtractor } from "../extract/extract.ts";
import type { Models } from "../models/client.ts";
import { searchNotes } from "../search/search.ts";
import { HttpError } from "./errors.ts";
import { checkClock, unknownMemory } from "./memory.ts";
import { saveSession } from "./save.ts";
import { newSessionBody, newUserBody, searchBody } from "./schemas.ts";

export function createApp({ db, models }: { db: Db; models: Models }) {
  const extractor = createExtractor({ db, models });
  const app = express();

  // The largest chat in the data is 79 KB, and more once special characters are escaped.
  app.use(express.json({ limit: "1mb" }));

  app.post("/users", async (req, res) => {
    const { id, config } = check(newUserBody, req.body);
    const created = await db
      .insert(memUsers)
      .values({ id, config })
      .onConflictDoNothing()
      .returning();
    if (created.length === 0) throw new HttpError(409, `There is already a memory "${id}".`);
    res.status(201).json({ id });
  });

  app.post("/users/:id/sessions", async (req, res) => {
    const session = check(newSessionBody, req.body);
    const saved = await saveSession({ db, models, extractor }, req.params.id, session);
    res.status(201).json({
      notes_created: saved.notesCreated,
      messages_with_notes: saved.messagesWithNotes,
    });
  });

  app.post("/users/:id/search", async (req, res) => {
    const { query, time, limit } = check(searchBody, req.body);
    const userId = req.params.id;
    await checkClock(db, userId, time);
    res.json({ notes: await searchNotes({ db, models }, { userId, query, time, limit }) });
  });

  app.delete("/users/:id", async (req, res) => {
    const { id } = req.params;
    const deleted = await db.delete(memUsers).where(eq(memUsers.id, id)).returning();
    if (deleted.length === 0) throw unknownMemory(id);
    res.status(204).end();
  });

  app.use(sendError);
  return app;
}

function check<Schema extends z.ZodType>(schema: Schema, body: unknown): z.infer<Schema> {
  const result = schema.safeParse(body);
  if (!result.success) throw new HttpError(400, z.prettifyError(result.error));
  return result.data;
}

const sendError: ErrorRequestHandler = (error, _req, res, _next) => {
  // Express marks errors in the request itself, such as broken JSON, with "expose". The
  // status of any other error is not ours to pass on: OpenAI's errors have one too.
  if (error instanceof HttpError || error.expose === true) {
    res.status(error.status).json({ error: error.message });
    return;
  }
  console.error(error);
  res.status(500).json({ error: String(error.message ?? error) });
};
