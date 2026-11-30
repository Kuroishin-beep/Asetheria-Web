import { readJsonBody, sessionsBody, syncGuard, syncJson, syncPreflight, upsertSessions } from "@/lib/foundry-sync";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Session logs written in Foundry become (or update) `session` entries, matched by Foundry id. */
export async function POST(request: Request) {
  const denied = syncGuard(request);
  if (denied) return denied;
  const parsed = sessionsBody.safeParse(await readJsonBody(request));
  if (!parsed.success) return syncJson(request, { error: parsed.error.issues[0]?.message ?? "Invalid session list." }, 400);
  try {
    return syncJson(request, await upsertSessions(parsed.data));
  } catch (err) {
    console.error("foundry session push failed", err);
    return syncJson(request, { error: "The session logs could not be saved." }, 500);
  }
}

export function OPTIONS(request: Request) {
  return syncPreflight(request);
}
