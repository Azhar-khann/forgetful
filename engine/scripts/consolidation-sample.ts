// Labels the notes of four development memories at effort none and at effort low, to choose
// between the two and to learn what consolidation will cost (spec section 8.3, "Choosing the
// effort"). It reads the plain memories from the database and changes no note. The results go
// to results/dev/consolidation-sample/.
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { and, eq, gt, max } from "drizzle-orm";
import { inBatches, labelNotes } from "../src/consolidate/label.ts";
import { type Effort, RELATIONS, type Relation } from "../src/consolidate/request.ts";
import { connect } from "../src/db/connect.ts";
import { notes, usage } from "../src/db/schema.ts";
import { createModels } from "../src/models/client.ts";
import { type Candidate, findCandidates, type NoteText } from "../src/rules/candidates.ts";
import { compareRuns, TEAM_MEMORY } from "./consolidationCompare.ts";

const MEMORIES = {
  q_61c026584f88__plain: "knowledge-update",
  q_275ca884cc41__plain: "knowledge-update",
  q_0663852a7025__plain: "multi-session",
  q_8137f558a4cf__plain: "temporal-reasoning",
};
const EFFORTS: Effort[] = ["none", "low"];
const CANDIDATES = { threshold: 0.6, limit: 10 };
const LABELS = [...RELATIONS, "UNRELATED"] as const;
const DISAGREEMENTS = 40;
const AGREEMENTS = 10;
const WORKERS = 8;

if (process.env.MODEL_MODE) throw new Error("This sample is live. Unset MODEL_MODE to run it.");

const root = (path: string) => fileURLToPath(new URL(`../../${path}`, import.meta.url));
const OUT = root("results/dev/consolidation-sample");

interface Pair {
  memory: string;
  day: string;
  newNote: NoteText;
  candidate: Candidate;
}

interface Labelled {
  label: (typeof LABELS)[number];
  reason: string;
}

// What one effort did in one memory.
interface Spent {
  batches: number;
  calls: number;
  input: number;
  output: number;
  reasoning: number;
  cost: number;
}

const pairKey = (newNote: number, candidate: number) => `${newNote}:${candidate}`;
const keyOf = (pair: Pair) => pairKey(pair.newNote.id, pair.candidate.id);
const sum = (values: number[]) => values.reduce((total, value) => total + value, 0);

const { client, db } = connect();
const models = createModels({ db });

// --- reading the memories ---

// The memory's notes with their candidates, by day.
async function readDays(memory: string) {
  const rows = await db
    .select({ id: notes.id, text: notes.text, createdAt: notes.createdAt })
    .from(notes)
    .where(and(eq(notes.userId, memory), eq(notes.status, "active")))
    .orderBy(notes.id);
  if (rows.length === 0) throw new Error(`There is no memory ${memory}.`);

  const days = new Map<string, typeof rows>();
  for (const row of rows) {
    const day = row.createdAt.slice(0, 10);
    days.set(day, [...(days.get(day) ?? []), row]);
  }
  return inParallel([...days].sort(([a], [b]) => (a < b ? -1 : 1)), async ([day, dayNotes]) => {
    const newNotes = dayNotes.map(({ id, text }) => ({ id, text }));
    return { day, notes: await findCandidates(db, { id: memory }, newNotes, CANDIDATES) };
  });
}

type Day = Awaited<ReturnType<typeof readDays>>[number];

const pairsOf = (memory: string, days: Day[]): Pair[] =>
  days.flatMap(({ day, notes }) =>
    notes.flatMap(({ id, text, candidates }) =>
      candidates.map((candidate) => ({ memory, day, newNote: { id, text }, candidate })),
    ),
  );

const callsOf = (days: Day[]) => sum(days.map(({ notes }) => inBatches(notes).length));

// --- labelling ---

async function labelMemory(days: Day[], effort: Effort) {
  const before = (await db.select({ id: max(usage.id) }).from(usage))[0]?.id ?? 0;
  // The calls are the ones labelNotes makes for a whole day, but made in parallel.
  const batches = days.flatMap(({ notes }) => inBatches(notes));
  const relations: Relation[] = [];
  const failed = new Set<string>();
  // Why each answer that was asked for again failed the check.
  const problems: string[] = [];
  const onBadAnswer = (problem: string) => problems.push(problem);
  await inParallel(batches, async (batch) => {
    try {
      // No memory's id: the plain memory's own usage should not include this.
      const labelled = await labelNotes(models, batch, { effort, userId: null, onBadAnswer });
      // From task 3.6 on, the pairs the quote check dropped are returned too; they are no labels.
      relations.push(...labelled.filter(({ dropped }) => dropped === null));
    } catch (error) {
      console.error(`FAILED: ${error}`);
      for (const { id, candidates } of batch) {
        for (const candidate of candidates) failed.add(pairKey(id, candidate.id));
      }
    }
  });

  const rows = await db
    .select()
    .from(usage)
    .where(and(gt(usage.id, before), eq(usage.phase, "consolidate")));
  const spent: Spent = {
    batches: batches.length,
    calls: rows.length,
    input: sum(rows.map((row) => row.inputTokens)),
    output: sum(rows.map((row) => row.outputTokens)),
    reasoning: sum(rows.map((row) => row.reasoningTokens)),
    cost: sum(rows.map((row) => row.costUsd)),
  };
  return { relations, failed, problems, spent };
}

async function inParallel<T, R>(items: T[], run: (item: T) => Promise<R>): Promise<R[]> {
  const results: R[] = Array(items.length);
  let next = 0;
  const work = async () => {
    while (next < items.length) {
      const i = next++;
      results[i] = await run(items[i]!);
    }
  };
  await Promise.all(Array.from({ length: WORKERS }, work));
  return results;
}

// --- writing ---

function table(header: string[], rows: (string | number)[][]): string {
  const lines = [header, ["---", ...header.slice(1).map(() => "---:")], ...rows];
  return lines.map((cells) => `| ${cells.join(" | ")} |`).join("\n");
}

const percent = (part: number, whole: number) => `${((100 * part) / whole).toFixed(1)}%`;
const dollars = (value: number, digits = 2) => `$${value.toFixed(digits)}`;
const count = (value: number) => value.toLocaleString("en-US");

// Up to `most` pairs, taken from the memories in turn. Within a memory the order is that of
// a hash, so it is mixed but always the same.
function spread(pairs: Pair[], most: number): Pair[] {
  const hash = ({ newNote, candidate }: Pair) =>
    createHash("sha256").update(`${newNote.text}\n${candidate.text}`).digest("hex");
  const queues = Object.keys(MEMORIES).map((memory) =>
    pairs
      .filter((pair) => pair.memory === memory)
      .map((pair) => ({ pair, hash: hash(pair) }))
      .sort((a, b) => (a.hash < b.hash ? -1 : 1))
      .map(({ pair }) => pair),
  );
  const chosen: Pair[] = [];
  while (chosen.length < most && queues.some((queue) => queue.length > 0)) {
    for (const queue of queues) {
      const pair = queue.shift();
      if (pair && chosen.length < most) chosen.push(pair);
    }
  }
  return chosen;
}

try {
  const days = new Map<string, Day[]>();
  for (const memory of Object.keys(MEMORIES)) days.set(memory, await readDays(memory));
  const pairs = [...days].flatMap(([memory, memoryDays]) => pairsOf(memory, memoryDays));
  console.log(`${pairs.length} pairs`);

  const listed = new Map(EFFORTS.map((effort) => [effort, new Map<string, Labelled>()]));
  const spent = new Map(EFFORTS.map((effort) => [effort, new Map<string, Spent>()]));
  const unlabelled = new Set<string>();
  const badAnswers: { memory: string; effort: Effort; problem: string }[] = [];
  for (const [memory, memoryDays] of days) {
    for (const effort of EFFORTS) {
      const result = await labelMemory(memoryDays, effort);
      spent.get(effort)!.set(memory, result.spent);
      for (const key of result.failed) unlabelled.add(key);
      for (const problem of result.problems) badAnswers.push({ memory, effort, problem });
      for (const { newNote, candidate, relation, reason } of result.relations) {
        listed.get(effort)!.set(pairKey(newNote, candidate), { label: relation, reason });
      }
      const { calls, cost } = result.spent;
      console.log(
        `${memory}, effort ${effort}: ${calls} calls, ${result.relations.length} relations, ` +
          dollars(cost, 4),
      );
    }
  }

  // How a pair was labelled. A pair that was not listed is unrelated.
  const labelOf = (effort: Effort, pair: Pair): Labelled =>
    listed.get(effort)!.get(keyOf(pair)) ?? { label: "UNRELATED", reason: "" };
  const labelled = pairs.filter((pair) => !unlabelled.has(keyOf(pair)));
  const agree = (pair: Pair) => labelOf("none", pair).label === labelOf("low", pair).label;
  const disagreed = labelled.filter((pair) => !agree(pair));
  const agreed = labelled.filter((p) => agree(p) && labelOf("none", p).label !== "UNRELATED");

  // What one development run would send, from all 100 plain memories. This makes no calls.
  const devIds = readFileSync(root("eval/splits/dev.txt"), "utf8").trim().split(/\s+/);
  const devDays: Day[][] = [];
  for (const id of devIds) {
    const hashed = createHash("sha256").update(id).digest("hex").slice(0, 12);
    devDays.push(await readDays(`q_${hashed}__plain`));
  }
  const devPairs = sum(devDays.map((memoryDays) => pairsOf("", memoryDays).length));
  const devCalls = sum(devDays.map(callsOf));

  mkdirSync(OUT, { recursive: true });
  writeLabels();
  const badLines = badAnswers.map((bad) => `${JSON.stringify(bad)}\n`);
  writeFileSync(`${OUT}/bad-answers.jsonl`, badLines.join(""));
  writeHandcheck();
  writeSummary();
  console.log(`Written to ${OUT}`);

  function writeLabels() {
    for (const effort of EFFORTS) {
      const lines = pairs
        .filter((pair) => listed.get(effort)!.has(keyOf(pair)))
        .map((pair) => {
          const { label, reason } = labelOf(effort, pair);
          const { similarity, ...candidate } = pair.candidate;
          const { memory, day, newNote } = pair;
          const fields = { memory, day, new_note: newNote, candidate, similarity };
          return JSON.stringify({ ...fields, relation: label, reason });
        });
      writeFileSync(`${OUT}/labels-${effort}.jsonl`, lines.map((line) => `${line}\n`).join(""));
    }
  }

  function writeHandcheck() {
    let number = 0;
    const entry = (pair: Pair) => {
      const labels = EFFORTS.map((effort) => {
        const { label, reason } = labelOf(effort, pair);
        return `- **Effort ${effort}:** ${label}${reason && `. ${reason}`}`;
      });
      return `\
### ${++number}. ${pair.memory}, ${pair.day}

- **New note** (${pair.newNote.id}): ${pair.newNote.text}
- **Older note** (${pair.candidate.id}): ${pair.candidate.text}
- **Similarity:** ${pair.candidate.similarity.toFixed(3)}
${labels.join("\n")}

Right label:
`;
    };
    const unsure = spread(disagreed, DISAGREEMENTS);
    const sure = spread(agreed, AGREEMENTS);
    const text = `\
# Consolidation labels to check by hand

Write SAME, UPDATES, REMOVES or UNRELATED after each "Right label:".

A label hides one note, so a pair gets one only if nothing that is still true in the hidden note
goes missing. When in doubt: UNRELATED.

- SAME (hides the new note): every name, number, place and detail in the new note is already in the
  older one.
- UPDATES (hides the older note): everything in the older note is either said again in the new one
  or no longer true because of it.
- REMOVES (hides the older note): the new note says that what the older one tells has ended or is no
  longer true, and the older one holds nothing else that is still true.
- UNRELATED: everything else. Both notes stay.

## The efforts disagree: ${unsure.length} of ${disagreed.length} pairs

${unsure.map(entry).join("\n")}
## The efforts agree on a relation: ${sure.length} of ${agreed.length} pairs

${sure.map(entry).join("\n")}`;
    writeFileSync(`${OUT}/handcheck.md`, text);
  }

  function writeSummary() {
    const related = labelled.filter((pair) => EFFORTS.some((e) => listed.get(e)!.has(keyOf(pair))));
    const withLabel = (effort: Effort, label: string) =>
      labelled.filter((pair) => labelOf(effort, pair).label === label);

    const sampleRows = [...days].map(([memory, memoryDays]) => {
      const all = memoryDays.flatMap(({ notes }) => notes);
      const sent = all.filter(({ candidates }) => candidates.length > 0);
      const memoryPairs = sum(sent.map(({ candidates }) => candidates.length));
      const kind = MEMORIES[memory as keyof typeof MEMORIES];
      return [memory, kind, memoryDays.length, all.length, sent.length, memoryPairs];
    });

    const labelRows = LABELS.map((label) => [
      label,
      ...EFFORTS.map((effort) => count(withLabel(effort, label).length)),
    ]);

    const matrixRows = LABELS.map((none) => [
      `none: ${none}`,
      ...LABELS.map((low) =>
        count(withLabel("none", none).filter((pair) => labelOf("low", pair).label === low).length),
      ),
    ]);

    const similarityRows = RELATIONS.flatMap((relation) =>
      EFFORTS.map((effort) => {
        const values = withLabel(effort, relation)
          .map(({ candidate }) => candidate.similarity)
          .sort((a, b) => a - b);
        const at = (share: number) =>
          values.length === 0 ? "-" : values[Math.floor(share * (values.length - 1))]!.toFixed(2);
        return [`${relation}, effort ${effort}`, values.length, at(0.1), at(0.5), at(0.9)];
      }),
    );

    const spentCells = (s: Spent) => [
      count(s.calls),
      s.calls - s.batches,
      count(s.input),
      count(s.output),
      count(s.reasoning),
      dollars(s.cost, 4),
    ];
    const costRows = EFFORTS.flatMap((effort) => {
      const byMemory = [...spent.get(effort)!];
      const total = { batches: 0, calls: 0, input: 0, output: 0, reasoning: 0, cost: 0 };
      for (const [, s] of byMemory) {
        for (const field of Object.keys(total) as (keyof Spent)[]) total[field] += s[field];
      }
      return [
        ...byMemory.map(([memory, s]) => [`${effort}, ${memory}`, ...spentCells(s)]),
        [`**${effort}, all four**`, ...spentCells(total)],
      ];
    });

    const sampleCost = (effort: Effort) =>
      sum([...spent.get(effort)!.values()].map(({ cost }) => cost));
    const devCost = (effort: Effort) => (sampleCost(effort) / pairs.length) * devPairs;
    const estimateRows = [
      ["One development run of `consolidate`, 100 questions", 1],
      ["The two test runs, `consolidate` and `all`, 400 questions each", 8],
    ].map(([run, times]) => [
      run as string,
      ...EFFORTS.map((effort) => dollars(devCost(effort) * (times as number))),
    ]);

    const failures = unlabelled.size === 0 ? "" : `\n${unlabelled.size} pairs got no label, \
because their call gave three bad answers in a row. They are left out below.\n`;

    const text = `\
# Consolidation sample

Every day's new notes in four development memories of plain, each with up to ${CANDIDATES.limit} \
older notes of
similarity ${CANDIDATES.threshold} or more, labelled by \`gpt-6-luna\` once at effort none and \
once at effort low. No note
was changed.

${table(["Memory", "Kind", "Days", "Notes", "Notes with candidates", "Pairs"], sampleRows)}
${failures}
## Labels

${table(["Label", "Effort none", "Effort low"], labelRows)}

## Agreement

- Of all ${count(labelled.length)} pairs, the two efforts give \
${count(labelled.length - disagreed.length)} the same label \
(${percent(labelled.length - disagreed.length, labelled.length)}).
- Of the ${count(related.length)} pairs that at least one effort lists, they agree on \
${count(agreed.length)} (${percent(agreed.length, related.length)}).

${table(["", ...LABELS.map((label) => `low: ${label}`)], matrixRows)}

## Similarity of the pairs with a relation

${table(["", "Pairs", "10th percentile", "Median", "90th percentile"], similarityRows)}

## Cost of the sample

"Asked again" counts the calls made because an answer failed the check. Reasoning tokens are part
of the output tokens.

${table(
  ["Effort, memory", "Calls", "Asked again", "Input tokens", "Output tokens", "Reasoning", "Cost"],
  costRows,
)}

## Estimated cost of consolidation

${table(["Run", "Effort none", "Effort low"], estimateRows)}

The sample's cost per pair, times the pairs of all 100 development memories: \
${count(devPairs)}, in
${count(devCalls)} calls. (The sample has ${count(pairs.length)} pairs, in \
${count(sum([...days.values()].map(callsOf)))} calls.) The test runs are eight times that.
It is an upper estimate. In a real run, notes that were merged, replaced, removed or faded are no
longer candidates.

${compareRuns({
  runs: [
    { name: "First", folder: `${OUT}/first` },
    { name: "Second", folder: `${OUT}/second` },
    { name: "Third", folder: OUT },
  ],
  notes: sum([...days.values()].map((d) => sum(d.map(({ notes }) => notes.length)))),
  teamMemory: days.get(TEAM_MEMORY)!.flatMap(({ notes }) => notes),
})}`;
    writeFileSync(`${OUT}/summary.md`, text);
  }
} finally {
  await client.end();
}
