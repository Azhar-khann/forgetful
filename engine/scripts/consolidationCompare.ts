// Compares a run of the consolidation sample with the first one, which was made before the
// instructions were tightened (spec section 8.3).
import { readFileSync } from "node:fs";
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

interface Compared {
  // The folders of the two runs.
  first: string;
  now: string;
  // How many notes the sample has.
  notes: number;
  // The notes of TEAM_MEMORY.
  teamMemory: NoteText[];
}

function table(header: string[], rows: (string | number)[][], align = "---:"): string {
  const lines = [header, ["---", ...header.slice(1).map(() => align)], ...rows];
  return lines.map((cells) => `| ${cells.join(" | ")} |`).join("\n");
}

const readLabels = (folder: string, effort: Effort): Label[] =>
  readFileSync(`${folder}/labels-${effort}.jsonl`, "utf8")
    .split("\n")
    .filter((line) => line !== "")
    .map((line) => JSON.parse(line));

// The note that a label would hide.
const hidden = ({ relation, new_note, candidate }: Label): NoteText =>
  relation === "SAME" ? new_note : candidate;

export function compareRuns({ first, now, notes, teamMemory }: Compared): string {
  const runs = EFFORTS.flatMap((effort) => [
    { name: `First, ${effort}`, effort, run: "First", labels: readLabels(first, effort) },
    { name: `Now, ${effort}`, effort, run: "Now", labels: readLabels(now, effort) },
  ]);
  const row = (name: string, measure: (labels: Label[]) => number) => [
    name,
    ...runs.map(({ labels }) => measure(labels)),
  ];
  const countRows = [
    ...RELATIONS.map((relation) =>
      row(relation, (labels) => labels.filter((label) => label.relation === relation).length),
    ),
    row("**All three**", (labels) => labels.length),
    row(
      `Notes it would hide, of ${notes.toLocaleString("en-US")}`,
      (labels) => new Set(labels.map((label) => hidden(label).id)).size,
    ),
  ];

  const teamNotes = teamMemory.filter(({ text }) => TEAM_SIZE.test(text));
  const teamIds = new Set(teamNotes.map(({ id }) => id));
  const teamRows = runs.flatMap(({ run, effort, labels }) => {
    const found = labels.filter(
      ({ memory, new_note, candidate }) =>
        memory === TEAM_MEMORY && (teamIds.has(new_note.id) || teamIds.has(candidate.id)),
    );
    if (found.length === 0) return [[run, effort, "none", "", "", "", ""]];
    return found.map((label) => {
      const { id } = hidden(label);
      return [
        run,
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
  for (const { labels } of runs) {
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
## Compared with the first run

The first run's files are in \`first/\`. Since then the instructions say that a pair gets a relation
only if nothing that is still true goes missing. SAME hides the new note; UPDATES and REMOVES hide
the older one.

${table(["", ...runs.map(({ name }) => name)], countRows)}

### The team size in ${TEAM_MEMORY}

Its question asks how many engineers the user led at first, and how many now. The notes that say so:

${listNotes(teamNotes.map(({ id, text }) => [id, text]))}

Every label on these notes. A number in bold is one of them that would be hidden.

${table(["Run", "Effort", "Relation", "New note", "Older note", "Hides", "Reason"], teamRows, "---")}

The other notes in the table:

${listNotes([...others].sort(([a], [b]) => a - b)) || "None."}
`;
}
