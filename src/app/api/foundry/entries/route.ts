import { entriesQuery, exportEntries, syncGuard, syncJson, syncPreflight } from "@/lib/foundry-sync";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/**
 * One page of codex entries as HTML for Foundry journals.
 * ?scope=player|dm &kinds=location,npc &offset=0 &limit=200 &since=<ISO date>
 * The player scope never contains a secret entry, a secret block or DM notes.
 */
export async function GET(request: Request) {
  const denied = syncGuard(request);
  if (denied) return denied;
  const parsed = entriesQuery.safeParse(Object.fromEntries(new URL(request.url).searchParams));
  if (!parsed.success) return syncJson(request, { error: parsed.error.issues[0]?.message ?? "Invalid query." }, 400);
  try {
    return syncJson(request, await exportEntries(parsed.data));
  } catch (err) {
    console.error("foundry entries export failed", err);
    return syncJson(request, { error: "The codex could not be read just now." }, 500);
  }
}

export function OPTIONS(request: Request) {
  return syncPreflight(request);
}
