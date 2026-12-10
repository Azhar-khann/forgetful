// Prints, for the memories of one version or check, what their stats do not show (task 4.1):
// each config the memories were made with, and how many reinforcement touches, by search and by
// repeat, found the note already at its strength cap, so that they added nothing. With --since,
// also their model calls from that time on, by phase. A memory's stats count every call ever
// made for its id, and the usage table keeps them when a memory is deleted, so a version run
// again counts its earlier runs too; a start time gives one run's calls. It reads the database
// and changes nothing. The memories are named by their ids only. With --out, the same is also
// written there as JSON.
//   npm run memories:check -- reinforce [--since 2026-12-10T07:33:05Z] [--out x.json]
import { writeFileSync } from "node:fs";
import { parseArgs } from "node:util";
import { sql } from "drizzle-orm";
import { connect } from "../src/db/connect.ts";

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: { since: { type: "string" }, out: { type: "string" } },
});
const [name] = positionals;
const since = values.since === undefined ? undefined : new Date(values.since);
const badName = !name || positionals.length > 1 || !/^[a-z0-9.-]+$/.test(name);
if (badName || Number.isNaN(since?.getTime())) {
  console.error(
    "Give a version or check, for example: npm run memories:check -- reinforce " +
      "[--since 2026-12-10T07:33:05Z] [--out x.json]",
  );
  process.exit(1);
}
// Memory ids end in __<name> (eval/runner/run.py).
const ids = `%\\_\\_${name}`;
// A touch's "before" is the note's effective strength. Decay makes it a little less than the cap
// as soon as any time passes, so the cap is only hit exactly; the margin is for rounding.
const MARGIN = 1e-9;

const { client, db } = connect();
try {
  const configs = await db.execute<{ config: object; memories: number }>(sql`
    select config, count(*)::int as memories from mem_users where id like ${ids}
    group by config order by memories desc`);
  const touches = await db.execute<{ by: string; touches: number; at_cap: number }>(sql`
    select e.details->>'by' as by, count(*)::int as touches,
      (count(*) filter (where (e.details->>'before')::float8
        >= (u.config->'reinforcement'->>'strength_cap')::float8 - ${MARGIN}))::int as at_cap
    from note_events e
      join notes n on n.id = e.note_id
      join mem_users u on u.id = n.user_id
    where u.id like ${ids} and e.event = 'reinforced'
    group by 1 order by 1`);
  const usage = since
    ? await db.execute<{ phase: string; calls: number; cost_usd: number }>(sql`
        select phase, count(*)::int as calls, sum(cost_usd)::float8 as cost_usd from usage
        where user_id like ${ids} and called_at >= ${since.toISOString()}
        group by phase order by phase`)
    : undefined;
  const zero = { touches: 0, at_cap: 0 };
  const byKind = (by: string) => {
    const row = touches.find((row) => row.by === by);
    return row ? { touches: row.touches, at_cap: row.at_cap } : zero;
  };
  const result = {
    name,
    memories: configs.reduce((sum, { memories }) => sum + memories, 0),
    configs: configs.map(({ config, memories }) => ({ config, memories })),
    touches: { search: byKind("search"), repeat: byKind("repeat") },
    ...(usage && {
      usage_since: since!.toISOString(),
      usage: Object.fromEntries(usage.map(({ phase, ...rest }) => [phase, rest])),
    }),
  };
  const text = JSON.stringify(result, null, 2);
  console.log(text);
  if (values.out) writeFileSync(values.out, `${text}\n`);
} finally {
  await client.end();
}
