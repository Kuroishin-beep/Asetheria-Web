/**
 * Removes dashes used as punctuation (— – and a spaced " - ") from every entry's name, summary,
 * body, DM notes and fields, and from secret blocks. Rules: scripts/lib/dashes.ts.
 *
 *   npx tsx scripts/strip-dashes.ts --target local|neon [--dry-run] [--samples 20]
 *
 * --target picks .env.local or .env.neon. Changed rows get a fresh updated_at (so a Foundry
 * "Pull changes" picks them up). Take a backup first: this writes no revisions.
 */
import fs from "node:fs";
import path from "node:path";
import { neon } from "@neondatabase/serverless";
import { Client } from "pg";
import { fixFields, fixName, fixText, fixValue, hasDash } from "./lib/dashes";

const REPO = path.resolve(__dirname, "..");
const arg = (n: string) => {
  const i = process.argv.indexOf(`--${n}`);
  return i >= 0 ? process.argv[i + 1] : undefined;
};
const target = arg("target");
const dryRun = process.argv.includes("--dry-run");
const samples = Number(arg("samples") ?? 12);

function databaseUrl(): string {
  if (target !== "local" && target !== "neon") throw new Error("Pass --target local or --target neon.");
  const file = path.join(REPO, target === "neon" ? ".env.neon" : ".env.local");
  const m = fs.readFileSync(file, "utf8").match(/^DATABASE_URL\s*=\s*["']?([^"'\r\n]+)/m);
  if (!m) throw new Error(`No DATABASE_URL in ${path.basename(file)}`);
  return m[1];
}

type Row = { id: string; name: string; summary: string; body: string; dm_notes: string; fields: Record<string, string> };
type Q = { text: string; values: unknown[] };

function snippet(before: string, after: string): string {
  let i = 0;
  while (i < before.length && before[i] === after[i]) i++;
  const from = Math.max(0, i - 50);
  return `    - ${JSON.stringify(before.slice(from, i + 90))}\n    + ${JSON.stringify(after.slice(from, i + 90))}`;
}

async function main() {
  const url = databaseUrl();
  const isNeon = /neon\.tech|neon\.build/.test(url);
  const sql = isNeon ? neon(url) : null;
  const pg = isNeon ? null : new Client({ connectionString: url });
  await pg?.connect();
  const query = async <T>(text: string, values: unknown[] = []): Promise<T[]> =>
    sql ? ((await sql.query(text, values)) as T[]) : ((await pg!.query(text, values)).rows as T[]);
  const batch = async (qs: Q[]) => {
    if (sql) await sql.transaction(qs.map((q) => sql.query(q.text, q.values)));
    else for (const q of qs) await pg!.query(q.text, q.values);
  };

  const rows = await query<Row>("select id, name, summary, body, dm_notes, fields from entries");
  const secrets = await query<{ id: string; body: string }>("select id, body from entry_secrets");

  const changes: { row: Row; next: Row }[] = [];
  let statblockDashes = 0;
  for (const row of rows) {
    const next: Row = {
      ...row,
      name: fixName(row.name),
      summary: fixValue(row.summary),
      body: fixText(row.body),
      dm_notes: fixText(row.dm_notes),
      fields: fixFields(row.fields),
    };
    if (hasDash(row.fields?.statblock ?? "")) statblockDashes++;
    if (JSON.stringify(next) !== JSON.stringify(row)) changes.push({ row, next });
  }
  const secretChanges = secrets.map((s) => ({ ...s, next: fixText(s.body) })).filter((s) => s.next !== s.body);

  const count = (k: keyof Row) => changes.filter((c) => JSON.stringify(c.row[k]) !== JSON.stringify(c.next[k])).length;
  console.log(`\n  ${rows.length} entries read; ${changes.length} change (${target}${dryRun ? ", dry run" : ""})`);
  console.log(`  names ${count("name")} · summaries ${count("summary")} · bodies ${count("body")} · DM notes ${count("dm_notes")} · fields ${count("fields")} · secret blocks ${secretChanges.length}`);
  const left = changes.filter((c) => hasDash(c.next.name + c.next.summary + c.next.body + c.next.dm_notes)).length;
  console.log(`  entries still holding a dash afterwards: ${left}; stat-block fields left as written: ${statblockDashes}`);

  const pick = [...changes].sort(() => Math.random() - 0.5).slice(0, samples);
  for (const c of pick) {
    console.log(`\n  ${c.row.name}${c.next.name !== c.row.name ? `  ->  ${c.next.name}` : ""}`);
    for (const k of ["summary", "body", "dm_notes"] as const) if (c.row[k] !== c.next[k]) console.log(`   ${k}:\n${snippet(c.row[k], c.next[k])}`);
  }
  if (dryRun) {
    await pg?.end();
    return console.log("\n  Dry run: nothing written.\n");
  }

  const qs: Q[] = changes.map(({ next }) => ({
    text: "update entries set name=$2, summary=$3, body=$4, dm_notes=$5, fields=$6::jsonb, updated_at=now() where id=$1",
    values: [next.id, next.name, next.summary, next.body, next.dm_notes, JSON.stringify(next.fields)],
  }));
  qs.push(...secretChanges.map((s) => ({ text: "update entry_secrets set body=$2, updated_at=now() where id=$1", values: [s.id, s.next] })));
  for (let i = 0; i < qs.length; i += 50) {
    await batch(qs.slice(i, i + 50));
    if ((i / 50) % 20 === 0) console.log(`  … ${Math.min(i + 50, qs.length)} / ${qs.length}`);
  }
  // Backlink snippets are cut from bodies; tidy them the same way.
  await query("update links set context = regexp_replace(regexp_replace(context, '(\\d)\\s?[–—]\\s?(\\d)', '\\1 to \\2', 'g'), '\\s*[—–]\\s*', ', ', 'g') where context ~ '[—–]'");
  console.log(`\n  Done: ${changes.length} entries and ${secretChanges.length} secret blocks updated.\n`);
  await pg?.end();
}

main().catch((e) => {
  console.error(`\n  ${e instanceof Error ? e.message : String(e)}\n`);
  process.exit(1);
});
