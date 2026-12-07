// Loads one development question from the LongMemEval data, for the scripts here.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import type { Message } from "../src/extract/request.ts";

const root = (path: string) => fileURLToPath(new URL(`../../${path}`, import.meta.url));

// The only fields these scripts may look at.
interface DataQuestion {
  question_id: string;
  question: string;
  haystack_dates: string[];
  haystack_session_ids: string[];
  haystack_sessions: Message[][];
}

export interface DevChat {
  // The chat's position among the question's chats in date order, for example "s04".
  label: string;
  time: string;
  // The id in the data file. It must never be sent to the memory service.
  rawId: string;
  // Only role and content.
  messages: Message[];
}

export function loadDevQuestion(id: string): { question: string; chats: DevChat[] } {
  const devIds = readFileSync(root("eval/splits/dev.txt"), "utf8").split(/\s+/);
  if (!devIds.includes(id)) throw new Error(`${id} is not a development question.`);

  const data: DataQuestion[] = JSON.parse(
    readFileSync(root("data/longmemeval_s_cleaned.json"), "utf8"),
  );
  const found = data.find((item) => item.question_id === id);
  if (!found) throw new Error(`${id} is not in the data file.`);

  const chats = found.haystack_sessions
    .map((session, i) => ({
      time: toTime(found.haystack_dates[i]!),
      rawId: found.haystack_session_ids[i]!,
      messages: session.map(({ role, content }) => ({ role, content })),
    }))
    // The sort keeps chats with the same time in their order in the data file.
    .sort((a, b) => (a.time < b.time ? -1 : a.time > b.time ? 1 : 0))
    .map((chat, i) => ({ label: `s${String(i + 1).padStart(2, "0")}`, ...chat }));
  return { question: found.question, chats };
}

// "2023/08/16 (Wed) 09:37" becomes "2023-08-16T09:37:00".
function toTime(value: string): string {
  const match = /^(\d{4})\/(\d{2})\/(\d{2}) \(\w{3}\) (\d{2}:\d{2})$/.exec(value);
  if (!match) throw new Error(`Cannot read the date "${value}".`);
  const [, year, month, day, time] = match;
  return `${year}-${month}-${day}T${time}:00`;
}
