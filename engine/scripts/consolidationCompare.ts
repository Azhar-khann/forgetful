// Compares the runs of the consolidation sample (spec section 8.3): the first, before the
// instructions were tightened, the second, before every note in a call had one number, and
// any later one.
import { existsSync, readFileSync } from "node:fs";
import { type Effort, RELATIONS } from "../src/consolidate/request.ts";
import type { NoteText } from "../src/rules/candidates.ts";

// The memory of question 031748ae, which asks for both sizes of the user's team.
export const TEAM_MEMORY = "q_61c026584f88__plain";
const TEAM_SIZE = /\b(4|four|5|five) engineers\b/i;

const EFFORTS: Effort[] = ["none", "low"];

// A line of labels-none.jsonl or labels-low.jsonl.
interface Label {
  memory: string;
  new_note: NoteText;
  candidate: NoteText;
  relation: (typeof RELATIONS)[number];
  reason: string;
}

// A line of bad-answers.jsonl: why an answer failed the check and was asked for again.
interface BadAnswer {
  memory: string;
  effort: Effort;
  problem: string;
}

interface Run {
  name: string;
  folder: string;
}

interface Compared {
  // Oldest first.
  runs: Run[];
  // How many notes the sample has.
  notes: number;
  // The notes of TEAM_MEMORY.
  teamMemory: NoteText[];
}

function table(header: string[], rows: (string | number)[][], align = "---:"): string {
  const lines = [header, ["---", ...header.slice(1).map(() => align)], ...rows];
  return lines.map((cells) => `| ${cells.join(" | ")} |`).join("\n");
}

const readLines = <Line>(path: string): Line[] =>
  readFileSync(path, "utf8")
    .split("\n")
    .filter((line) => line !== "")
    .map((line) => JSON.parse(line));

// The reasons were not recorded before the third run, only how many there were, in the
// "Asked again" column of the run's summary.
function badAnswers({ folder }: Run): { counts: Record<Effort, number>; why?: BadAnswer[] } {
  const file = `${folder}/bad-answers.jsonl`;
  if (existsSync(file)) {
    const why = readLines<BadAnswer>(file);
    const count = (effort: Effort) => why.filter((bad) => bad.effort === effort).length;
    return { counts: { none: count("none"), low: count("low") }, why };
  }
  const summary = readFileSync(`${folder}/summary.md`, "utf8");
  const asked = (effort: Effort) => {
    const match = new RegExp(`\\*\\*${effort}, all four\\*\\* \\| [\\d,]+ \\| (\\d+) \\|`).exec(
      summary,
    );
    if (!match) throw new Error(`${folder}/summary.md has no row for effort ${effort}.`);
    return Number(match[1]);
  };
  return { counts: { none: asked("none"), low: asked("low") } };
}

// The note that a label would hide.
const hidden = ({ relation, new_note, candidate }: Label): NoteText =>
  relation === "SAME" ? new_note : candidate;

export function compareRuns({ runs, notes, teamMemory }: Compared): string {
  const columns = EFFORTS.flatMap((effort) =>
    runs.map((run) => ({
      ...run,
      effort,
      title: `${run.name}, ${effort}`,
      labels: readLines<Label>(`${run.folder}/labels-${effort}.jsonl`),
      asked: badAnswers(run).counts[effort],
    })),
  );
  const row = (name: string, measure: (column: (typeof columns)[number]) => number | string) => [
    name,
    ...columns.map(measure),
  ];
  const ofRelation = (relation: string) => (column: (typeof columns)[number]) =>
    column.labels.filter((label) => label.relation === relation).length;
  const countRows = [
    ...RELATIONS.map((relation) => row(relation, ofRelation(relation))),
    row("**All three**", ({ labels }) => labels.length),
    row(
      `Notes it would hide, of ${notes.toLocaleString("en-US")}`,
      ({ labels }) => new Set(labels.map((label) => hidden(label).id)).size,
    ),
    row("Answers asked for again", ({ asked }) => asked),
  ];

  const whyRows = runs.flatMap((run) =>
    (badAnswers(run).why ?? []).map(({ effort, memory, problem }) => [
      run.name,
      effort,
      memory,
      problem.replaceAll("|", "\\|"),
    ]),
  );
  const unrecorded = runs.filter((run) => !badAnswers(run).why).map(({ name }) => name);

  const teamNotes = teamMemory.filter(({ text }) => TEAM_SIZE.test(text));
  const teamIds = new Set(teamNotes.map(({ id }) => id));
  const teamRows = columns.flatMap(({ name, effort, labels }) => {
    const found = labels.filter(
      ({ memory, new_note, candidate }) =>
        memory === TEAM_MEMORY && (teamIds.has(new_note.id) || teamIds.has(candidate.id)),
    );
    if (found.length === 0) return [[name, effort, "none", "", "", "", ""]];
    return found.map((label) => {
      const { id } = hidden(label);
      return [
        name,
        effort,
        label.relation,
        label.new_note.id,
        label.candidate.id,
        teamIds.has(id) ? `**${id}**` : id,
        label.reason,
      ];
    });
  });
  // The other notes in those pairs.
  const others = new Map<number, string>();
  for (const { labels } of columns) {
    for (const { memory, new_note, candidate } of labels) {
      if (memory !== TEAM_MEMORY) continue;
      if (teamIds.has(new_note.id)) others.set(candidate.id, candidate.text);
      if (teamIds.has(candidate.id)) others.set(new_note.id, new_note.text);
    }
  }
  for (const id of teamIds) others.delete(id);
  const listNotes = (list: [number, string][]) =>
    list.map(([id, text]) => `- ${id}: ${text}`).join("\n");

  return `\
## Compared with the earlier runs

The earlier runs' files are in \`first/\` and \`second/\`. Since the first run, the instructions say
that a pair gets a relation only if nothing that is still true goes missing. Since the second,
every note in a call has one number, so a note cannot be paired with a copy of itself. SAME hides
the new note; UPDATES and REMOVES hide the older one.

${table(["", ...columns.map(({ title }) => title)], countRows)}

### Why answers were asked for again

${unrecorded.length > 0 ? `The reasons were not recorded in the ${unrecorded.join(" and ").toLowerCase()} run${unrecorded.length > 1 ? "s" : ""}.\n\n` : ""}\
${whyRows.length > 0 ? table(["Run", "Effort", "Memory", "Why"], whyRows, "---") : "No answer of a later run failed the check."}

### The team size in ${TEAM_MEMORY}

Its question asks how many engineers the user led at first, and how many now. The notes that say so:

${listNotes(teamNotes.map(({ id, text }) => [id, text]))}

Every label on these notes. A number in bold is one of them that would be hidden.

${table(["Run", "Effort", "Relation", "New note", "Older note", "Hides", "Reason"], teamRows, "---")}

The other notes in the table:

${listNotes([...others].sort(([a], [b]) => a - b)) || "None."}
`;
}
