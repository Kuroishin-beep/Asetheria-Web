import "server-only";
import { createHash, timingSafeEqual } from "node:crypto";
import { NextResponse } from "next/server";
import { and, asc, count, eq, gt, inArray, isNull, ne, sql } from "drizzle-orm";
import { z } from "zod";
import { db } from "@/db";
import { characters, entries, entrySecrets, revisions, users, type EntryKind } from "@/db/schema";
import { renderMarkdown, type WikiLinkResolver } from "@/lib/markdown";
import { buildNameIndex, normalizeName, parseAliases, slugify } from "@/lib/links";
import { splitAtMarkers } from "@/lib/secret-blocks";
import { rebuildLinksForEntry } from "@/lib/link-graph";
import { refreshEmbeddingsAfterResponse } from "@/lib/embedding-sync";
import { toCharacterInput, type FoundryActor } from "@/lib/character/foundry";
import { parseCharacterInput } from "@/lib/character/schema";
import { validateAndDerive } from "@/lib/character/engine";
import { advanceDate, getCalendar, MAX_ADVANCE_DAYS } from "@/lib/calendar-store";
import { parseEventDates } from "@/lib/events";

/**
 * The bridge between the codex and a Foundry VTT world (the `asetheria-codex-sync` module).
 *
 *  - Foundry pulls entries as HTML (player view or DM view) and files them as journals.
 *  - Foundry pushes session logs (journal pages) back as `session` entries.
 *  - Foundry pushes player characters back onto their owners' imported sheets.
 *
 * Every call carries `Authorization: Bearer <FOUNDRY_SYNC_TOKEN>`. The token is the whole of
 * the authentication — it grants DM-level read and the two writes above — so it lives only in
 * the site's environment and in the DM's own Foundry client settings. Browsers in Foundry call
 * cross-origin, so responses carry CORS headers for the origins in FOUNDRY_ORIGINS only.
 */

export const SYNC_VERSION = 1;
const MIN_TOKEN_LENGTH = 32;
export const SYNC_LIMITS = { pageDefault: 200, pageMax: 400, sessionsPerCall: 50, charactersPerCall: 20, sessionBody: 100_000 } as const;
const SYNC_AUTHOR = "Foundry sync";

// ------------------------------------------------------------------------------------ auth + CORS

function configuredToken(): string | null {
  const token = process.env.FOUNDRY_SYNC_TOKEN?.trim();
  return token && token.length >= MIN_TOKEN_LENGTH ? token : null;
}

const digest = (s: string) => createHash("sha256").update(s).digest();

function tokenMatches(request: Request, expected: string): boolean {
  const header = request.headers.get("authorization") ?? "";
  const match = header.match(/^Bearer\s+(\S+)\s*$/i);
  if (!match) return false;
  // Compare fixed-length digests so the comparison time says nothing about the token.
  return timingSafeEqual(digest(match[1]), digest(expected));
}

export function allowedOrigins(): string[] {
  return (process.env.FOUNDRY_ORIGINS ?? "http://localhost:30000")
    .split(",")
    .map((o) => o.trim().replace(/\/+$/, ""))
    .filter(Boolean);
}

function corsHeaders(request: Request): Record<string, string> {
  const headers: Record<string, string> = { Vary: "Origin", "Cache-Control": "no-store" };
  const origin = request.headers.get("origin");
  if (origin && allowedOrigins().includes(origin)) {
    headers["Access-Control-Allow-Origin"] = origin;
    headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type";
    headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS";
    headers["Access-Control-Max-Age"] = "600";
  }
  return headers;
}

export function syncJson(request: Request, body: unknown, status = 200): NextResponse {
  return NextResponse.json(body, { status, headers: corsHeaders(request) });
}

export function syncPreflight(request: Request): NextResponse {
  return new NextResponse(null, { status: 204, headers: corsHeaders(request) });
}

/** Null when the call may proceed; otherwise the response to send. */
export function syncGuard(request: Request): NextResponse | null {
  const expected = configuredToken();
  if (!expected) return syncJson(request, { error: "Foundry sync is not set up on this site (FOUNDRY_SYNC_TOKEN)." }, 503);
  if (!tokenMatches(request, expected)) return syncJson(request, { error: "That sync token is not valid." }, 401);
  return null;
}

export async function readJsonBody(request: Request): Promise<unknown> {
  try {
    return await request.json();
  } catch {
    return null;
  }
}

// ------------------------------------------------------------------------------------ pull: entries

export type SyncScope = "player" | "dm";

export const entriesQuery = z.object({
  scope: z.enum(["player", "dm"]).default("player"),
  kinds: z
    .string()
    .optional()
    .transform((v) => (v ? v.split(",").map((k) => k.trim()).filter(Boolean) : [])),
  offset: z.coerce.number().int().min(0).default(0),
  limit: z.coerce.number().int().min(1).max(SYNC_LIMITS.pageMax).default(SYNC_LIMITS.pageDefault),
  since: z
    .string()
    .optional()
    .transform((v, ctx) => {
      if (!v) return undefined;
      const d = new Date(v);
      if (Number.isNaN(d.getTime())) {
        ctx.addIssue({ code: z.ZodIssueCode.custom, message: "since must be an ISO date" });
        return z.NEVER;
      }
      return d;
    }),
});
export type EntriesQuery = z.infer<typeof entriesQuery>;

const VALID_KINDS = new Set<string>(entries.kind.enumValues);

function scopeConditions(scope: SyncScope) {
  const conds = [isNull(entries.archivedAt)];
  if (scope === "player") conds.push(ne(entries.visibility, "secret"));
  return conds;
}

async function resolverFor(scope: SyncScope): Promise<WikiLinkResolver> {
  const rows = await db
    .select({ id: entries.id, name: entries.name, slug: entries.slug, summary: entries.summary, kind: entries.kind, fields: entries.fields })
    .from(entries)
    .where(and(...scopeConditions(scope)));
  const byId = new Map(rows.map((r) => [r.id, r]));
  const index = buildNameIndex(rows.map((r) => ({ id: r.id, name: r.name, kind: r.kind, aliases: parseAliases(r.fields) })));
  return (name: string) => {
    const id = index.get(normalizeName(name));
    const hit = id ? byId.get(id) : undefined;
    return hit ? { slug: hit.slug, summary: hit.summary || undefined } : null;
  };
}

/** Renders a stored body; DM view turns secret blocks into Foundry's own revealable `<section class="secret">`. */
export function bodyToHtml(body: string, resolve: WikiLinkResolver, secrets: Map<string, string> | null): string {
  return splitAtMarkers(body)
    .map((part) => {
      if (part.type === "text") return part.text.trim() ? renderMarkdown(part.text, resolve) : "";
      const text = secrets?.get(part.id);
      return text ? `<section class="secret" id="secret-${part.id.replace(/[^a-z0-9]/g, "").slice(0, 16)}">${renderMarkdown(text, resolve)}</section>` : "";
    })
    .join("\n");
}

export async function exportEntries(q: EntriesQuery) {
  const kinds = q.kinds.filter((k) => VALID_KINDS.has(k)) as EntryKind[];
  const conds = scopeConditions(q.scope);
  if (kinds.length) conds.push(inArray(entries.kind, kinds));
  if (q.since) conds.push(gt(entries.updatedAt, q.since));
  const where = and(...conds);

  const [{ total }] = await db.select({ total: count() }).from(entries).where(where);
  const rows = await db
    .select({
      id: entries.id, slug: entries.slug, kind: entries.kind, name: entries.name, summary: entries.summary, body: entries.body,
      dmNotes: entries.dmNotes, fields: entries.fields, tags: entries.tags, visibility: entries.visibility,
      parentId: entries.parentId, updatedAt: entries.updatedAt,
    })
    .from(entries)
    .where(where)
    .orderBy(asc(entries.slug))
    .limit(q.limit)
    .offset(q.offset);

  const resolve = await resolverFor(q.scope);
  const parentIds = [...new Set(rows.map((r) => r.parentId).filter((v): v is string => Boolean(v)))];
  const parents = parentIds.length
    ? await db.select({ id: entries.id, slug: entries.slug, name: entries.name, visibility: entries.visibility }).from(entries).where(inArray(entries.id, parentIds))
    : [];
  const parentById = new Map(parents.filter((p) => q.scope === "dm" || p.visibility !== "secret").map((p) => [p.id, p]));

  let secretsByEntry = new Map<string, Map<string, string>>();
  if (q.scope === "dm" && rows.length) {
    const secretRows = await db.select().from(entrySecrets).where(inArray(entrySecrets.entryId, rows.map((r) => r.id)));
    secretsByEntry = secretRows.reduce((acc, s) => {
      const m = acc.get(s.entryId) ?? new Map<string, string>();
      m.set(s.id, s.body);
      return acc.set(s.entryId, m);
    }, new Map<string, Map<string, string>>());
  }

  const nextOffset = q.offset + rows.length < total ? q.offset + rows.length : null;
  return {
    version: SYNC_VERSION,
    scope: q.scope,
    total,
    offset: q.offset,
    nextOffset,
    entries: rows.map((r) => {
      const parent = r.parentId ? parentById.get(r.parentId) : undefined;
      return {
        slug: r.slug,
        kind: r.kind,
        name: r.name,
        summary: r.summary,
        visibility: r.visibility,
        tags: r.tags,
        fields: r.fields,
        parent: parent ? { slug: parent.slug, name: parent.name } : null,
        updatedAt: r.updatedAt.toISOString(),
        html: bodyToHtml(r.body, resolve, q.scope === "dm" ? secretsByEntry.get(r.id) ?? new Map() : null),
        dmHtml: q.scope === "dm" && r.dmNotes.trim() ? renderMarkdown(r.dmNotes, resolve) : "",
      };
    }),
  };
}

export async function countsByKind(scope: SyncScope) {
  const rows = await db.select({ kind: entries.kind, n: count() }).from(entries).where(and(...scopeConditions(scope))).groupBy(entries.kind);
  return Object.fromEntries(rows.map((r) => [r.kind, r.n]));
}

// ------------------------------------------------------------------------------------ push: sessions

export const sessionsBody = z.object({
  sessions: z
    .array(
      z.object({
        foundryId: z.string().trim().min(1).max(120),
        name: z.string().trim().min(1).max(200),
        body: z.string().max(SYNC_LIMITS.sessionBody),
        summary: z.string().trim().max(300).optional(),
        date: z.string().trim().max(60).optional(),
        visibility: z.enum(["public", "secret"]).default("public"),
      }),
    )
    .min(1)
    .max(SYNC_LIMITS.sessionsPerCall),
});

/** The account revisions are credited to: the first DM, named "Foundry sync" in the history. */
async function syncAuthorId(): Promise<string | null> {
  const [dm] = await db.select({ id: users.id }).from(users).where(eq(users.role, "dm")).orderBy(asc(users.createdAt)).limit(1);
  return dm?.id ?? null;
}

async function uniqueSlug(base: string): Promise<string> {
  const root = slugify(base);
  for (let n = 0; n < 500; n++) {
    const candidate = n === 0 ? root : `${root}-${n + 1}`;
    const [clash] = await db.select({ id: entries.id }).from(entries).where(eq(entries.slug, candidate)).limit(1);
    if (!clash) return candidate;
  }
  return `${root}-${Date.now()}`;
}

export async function upsertSessions(input: z.infer<typeof sessionsBody>) {
  const authorId = await syncAuthorId();
  const touched: string[] = [];
  const results: { foundryId: string; slug: string; state: "created" | "updated" | "unchanged" }[] = [];

  for (const s of input.sessions) {
    const summary = s.summary ?? "";
    const [current] = await db
      .select()
      .from(entries)
      .where(and(eq(entries.kind, "session"), sql`${entries.fields}->>'foundryId' = ${s.foundryId}`))
      .limit(1);

    if (!current) {
      const fields: Record<string, string> = { foundryId: s.foundryId, source: "Foundry VTT" };
      if (s.date) fields.date = s.date;
      const [row] = await db
        .insert(entries)
        .values({ kind: "session", slug: await uniqueSlug(s.name), name: s.name, summary, body: s.body, fields, tags: ["foundry"], visibility: s.visibility })
        .returning();
      await db.insert(revisions).values({ entryId: row.id, snapshot: { name: row.name }, action: "import", authorId, authorName: SYNC_AUTHOR });
      touched.push(row.id);
      results.push({ foundryId: s.foundryId, slug: row.slug, state: "created" });
      continue;
    }

    const same = current.name === s.name && current.body === s.body && current.summary === summary && current.archivedAt === null;
    if (same) {
      results.push({ foundryId: s.foundryId, slug: current.slug, state: "unchanged" });
      continue;
    }
    // A full snapshot first, so the change from Foundry can be reverted like any edit.
    const { embedding: _vector, ...content } = current;
    await db.insert(revisions).values({ entryId: current.id, snapshot: content as unknown as Record<string, unknown>, action: "update", authorId, authorName: SYNC_AUTHOR });
    const fields = { ...current.fields, foundryId: s.foundryId, ...(s.date ? { date: s.date } : {}) };
    await db
      .update(entries)
      .set({ name: s.name, body: s.body, summary, fields, archivedAt: null, bodySource: null, embedding: null, updatedAt: new Date() })
      .where(eq(entries.id, current.id));
    touched.push(current.id);
    results.push({ foundryId: s.foundryId, slug: current.slug, state: "updated" });
  }

  for (const id of touched) {
    const [row] = await db.select({ body: entries.body, fields: entries.fields }).from(entries).where(eq(entries.id, id)).limit(1);
    if (row) await rebuildLinksForEntry(id, row.body, row.fields);
  }
  refreshEmbeddingsAfterResponse(touched);
  return { results };
}

// ------------------------------------------------------------------------------------ push: characters

export const charactersBody = z.object({
  characters: z
    .array(
      z.object({
        username: z.string().trim().min(1).max(80),
        actor: z
          .object({ _id: z.string().min(1).max(64), name: z.string().min(1).max(200), type: z.string(), system: z.record(z.unknown()), items: z.array(z.record(z.unknown())).max(600) })
          .passthrough(),
      }),
    )
    .min(1)
    .max(SYNC_LIMITS.charactersPerCall),
});

type CharacterResult = { username: string; name: string; state: "created" | "updated" | "skipped"; reason?: string };

/**
 * Updates the imported sheet of each player's character, matched by Foundry actor id (then by name),
 * exactly as `scripts/import-foundry-players.ts` does. It never creates web accounts: a Foundry
 * player with no account on the site is reported as skipped.
 */
export async function upsertCharacters(input: z.infer<typeof charactersBody>) {
  const results: CharacterResult[] = [];
  const syncedAt = new Date().toISOString();
  for (const c of input.characters) {
    const actor = c.actor as unknown as FoundryActor;
    if (actor.type !== "character") {
      results.push({ username: c.username, name: actor.name, state: "skipped", reason: "not a player character" });
      continue;
    }
    const [account] = await db
      .select({ id: users.id })
      .from(users)
      .where(and(sql`lower(${users.username}) = lower(${c.username})`, eq(users.role, "player")))
      .limit(1);
    if (!account) {
      results.push({ username: c.username, name: actor.name, state: "skipped", reason: "no player account with this name on the site" });
      continue;
    }
    let built;
    try {
      const raw = toCharacterInput({ username: c.username, actor }, syncedAt);
      const parsed = parseCharacterInput(raw);
      if (!parsed.ok) throw new Error(parsed.problems.join("; "));
      const derived = validateAndDerive(parsed.value);
      if (!derived.ok || !derived.sheet) throw new Error(derived.problems.join(" "));
      built = { input: parsed.value, sheet: derived.sheet };
    } catch (err) {
      results.push({ username: c.username, name: actor.name, state: "skipped", reason: err instanceof Error ? err.message.slice(0, 300) : "could not read the sheet" });
      continue;
    }
    const [have] = await db
      .select({ id: characters.id })
      .from(characters)
      .where(sql`${characters.userId} = ${account.id} AND (${characters.input}->'imported'->>'sourceId' = ${actor._id} OR ${characters.name} = ${built.sheet.name})`)
      .orderBy(sql`(${characters.input}->'imported'->>'sourceId' = ${actor._id}) DESC NULLS LAST`)
      .limit(1);
    const values = { name: built.sheet.name, input: built.input, sheet: built.sheet, schemaVersion: built.input.schemaVersion, archivedAt: null, updatedAt: new Date() };
    if (have) await db.update(characters).set(values).where(eq(characters.id, have.id));
    else await db.insert(characters).values({ userId: account.id, ...values, shared: true });
    results.push({ username: c.username, name: built.sheet.name, state: have ? "updated" : "created" });
  }
  return { results };
}

// ------------------------------------------------------------------------------------ calendar

/** The world calendar, today's date and every dated event (players' or DM view). Null calendar when none is set up. */
export async function exportCalendar(scope: SyncScope) {
  const calendar = await getCalendar();
  if (!calendar) return { version: SYNC_VERSION, calendar: null, events: [] };
  const rows = await db
    .select({ slug: entries.slug, name: entries.name, summary: entries.summary, fields: entries.fields, visibility: entries.visibility })
    .from(entries)
    .where(and(eq(entries.kind, "event"), ...scopeConditions(scope)));
  const events = rows.flatMap((r) => {
    const parsed = parseEventDates(r.fields ?? {}, calendar.config);
    if (!parsed.ok || !parsed.dates.start) return [];
    return [{ slug: r.slug, name: r.name, summary: r.summary, visibility: r.visibility, start: parsed.dates.start, end: parsed.dates.end, era: r.fields?.era ?? "" }];
  });
  return { version: SYNC_VERSION, calendar, events };
}

export const advanceBody = z.object({ days: z.number().int().min(-MAX_ADVANCE_DAYS).max(MAX_ADVANCE_DAYS) });

/** Moves the world date (travel, downtime). Credited to the first DM account. */
export async function advanceCalendar(days: number) {
  const dmId = await syncAuthorId();
  if (!dmId) return { ok: false as const, error: "There is no DM account on the site." };
  return advanceDate({ id: dmId }, days);
}
